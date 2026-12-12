import { Text } from "@astryxdesign/core";
import { AlertDialog } from "@astryxdesign/core/AlertDialog";
import { Banner } from "@astryxdesign/core/Banner";
import { Button } from "@astryxdesign/core/Button";
import { HStack } from "@astryxdesign/core/HStack";
import { ProgressBar } from "@astryxdesign/core/ProgressBar";
import { SegmentedControl, SegmentedControlItem } from "@astryxdesign/core/SegmentedControl";
import { useState } from "react";

import { useEmbedding } from "../hooks/useEmbedding";
import { usePrediction } from "../hooks/usePrediction";

function formatMB(bytes: number): string {
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export function EmbeddingSourceControl() {
  const { source, setSource, modelStatus, isCached, loadLocalModel } = useEmbedding();
  const { isPredicting } = usePrediction();
  const [isConfirmOpen, setIsConfirmOpen] = useState(false);

  const handleSourceChange = (nextValue: string) => {
    if (nextValue !== "server" && nextValue !== "local") return;

    if (nextValue === "server") {
      setSource("server");
      return;
    }

    if (modelStatus === "ready" || modelStatus === "loading" || isCached) {
      setSource("local");
      void loadLocalModel();
      return;
    }

    setIsConfirmOpen(true);
  };

  const handleConfirmDownload = () => {
    setIsConfirmOpen(false);
    setSource("local");
    void loadLocalModel();
  };

  return (
    <>
      <HStack gap={2} align="center">
        <Text size="sm">推論模式</Text>
        <SegmentedControl
          value={source}
          onChange={handleSourceChange}
          label="推論模式"
          isDisabled={isPredicting}
          disabledMessage="分析進行中，暫時無法切換"
        >
          <SegmentedControlItem value="server" label="伺服器" />
          <SegmentedControlItem value="local" label="本機" />
        </SegmentedControl>
      </HStack>

      <AlertDialog
        isOpen={isConfirmOpen}
        onOpenChange={setIsConfirmOpen}
        title="切換至本機分析"
        description="首次使用本機分析需要下載模型，可能需要一些時間。下載期間可隨時切回伺服器進行分析。"
        cancelLabel="取消"
        actionLabel="開始下載"
        actionVariant="primary"
        onAction={handleConfirmDownload}
        width={600}
      />
    </>
  );
}

export function EmbeddingStatusBar() {
  const { source, setSource, modelStatus, downloadProgress, error, loadLocalModel } =
    useEmbedding();

  if (source !== "local") {
    return null;
  }

  if (modelStatus === "loading") {
    const hasKnownTotal =
      downloadProgress !== null &&
      downloadProgress.total !== null &&
      downloadProgress.total > 0 &&
      downloadProgress.loaded < downloadProgress.total;

    if (hasKnownTotal && downloadProgress.total !== null) {
      return (
        <div className="mt-[16px]">
          <ProgressBar
            value={downloadProgress.loaded}
            max={downloadProgress.total}
            label="正在下載本機模型…"
            hasValueLabel
            formatValueLabel={(value, max) =>
              `${formatMB(value)} / ${formatMB(max)} (${Math.round((value / max) * 100)}%)`
            }
          />
        </div>
      );
    }

    const isInitializing =
      downloadProgress !== null &&
      downloadProgress.total !== null &&
      downloadProgress.loaded >= downloadProgress.total;

    return (
      <div className="mt-[16px]">
        <ProgressBar
          isIndeterminate
          label={isInitializing ? "正在初始化本機模型…" : "正在準備本機模型…"}
        />
      </div>
    );
  }

  if (modelStatus === "error") {
    return (
      <div className="mt-[16px]">
        <Banner
          status="error"
          title="本機模型載入失敗"
          description={error ?? "無法在本機載入模型，請重試或切換回伺服器。"}
          endContent={
            <HStack gap={2}>
              <Button
                label="重試"
                variant="secondary"
                size="sm"
                onClick={() => void loadLocalModel()}
              />
              <Button
                label="改用伺服器"
                variant="ghost"
                size="sm"
                onClick={() => setSource("server")}
              />
            </HStack>
          }
        />
      </div>
    );
  }

  return null;
}
