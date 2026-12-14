import { AlertDialog } from "@astryxdesign/core/AlertDialog";
import { HStack } from "@astryxdesign/core/HStack";
import { InfoTip } from "@astryxdesign/core/InfoTip";
import { SegmentedControl, SegmentedControlItem } from "@astryxdesign/core/SegmentedControl";
import { Text } from "@astryxdesign/core/Text";
import { useState } from "react";

import { useEmbedding } from "../hooks/useEmbedding";
import { usePrediction } from "../hooks/usePrediction";

export function EmbeddingSourceControl() {
  const { isLocalSupported, source, setSource, modelStatus, isCached, loadLocalModel } =
    useEmbedding();
  const { isPredicting } = usePrediction();
  const [isConfirmOpen, setIsConfirmOpen] = useState(false);

  if (!isLocalSupported) {
    return null;
  }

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
        <SegmentedControl
          value={source}
          onChange={handleSourceChange}
          size="sm"
          label="推論模式"
          className="shrink-0"
          isDisabled={isPredicting}
          disabledMessage="分析進行中，暫時無法切換"
        >
          <SegmentedControlItem value="server" label="伺服器" />
          <SegmentedControlItem value="local" label="本機" />
        </SegmentedControl>
        <InfoTip
          label="推論模式"
          content={
            <div className="p-[4px]">
              <div className="mb-[4px]">
                <Text size="sm" weight="bold" type="inherit">
                  推論模式
                </Text>
              </div>
              <div>
                <Text size="sm" weight="bold" type="inherit">
                  伺服器
                </Text>
                <Text size="sm" type="inherit">
                  ：免下載即可使用，原文直接送至伺服器分析。
                </Text>
              </div>
              <div>
                <Text size="sm" weight="bold" type="inherit">
                  本機
                </Text>
                <Text size="sm" type="inherit">
                  ：首次使用需下載模型，原文於瀏覽器處理，僅傳送語意特徵至伺服器推論。
                </Text>
              </div>
              <div className="mt-[4px]">
                <Text size="sm" type="inherit">
                  註：本機採用輕量模型，預測結果可能與伺服器略有差異，屬正常現象。
                </Text>
              </div>
            </div>
          }
        />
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
