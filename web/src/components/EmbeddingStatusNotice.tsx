import { Button } from "@astryxdesign/core/Button";
import { Card } from "@astryxdesign/core/Card";
import { HStack } from "@astryxdesign/core/HStack";
import { Icon } from "@astryxdesign/core/Icon";
import { IconButton } from "@astryxdesign/core/IconButton";
import { ProgressBar } from "@astryxdesign/core/ProgressBar";
import { StatusDot } from "@astryxdesign/core/StatusDot";
import { Text } from "@astryxdesign/core/Text";
import { VStack } from "@astryxdesign/core/VStack";
import { useState, type ReactNode } from "react";

import type { DownloadProgress } from "../contexts/EmbeddingContext";
import { useEmbedding } from "../hooks/useEmbedding";

function formatMB(bytes: number): string {
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function DownloadProgressCard({
  downloadProgress,
  isCached,
  onCancel,
}: {
  downloadProgress: DownloadProgress | null;
  isCached: boolean;
  onCancel: () => void;
}) {
  const hasKnownTotal =
    downloadProgress !== null &&
    downloadProgress.total !== null &&
    downloadProgress.total > 0 &&
    downloadProgress.loaded < downloadProgress.total;

  const isInitializing =
    downloadProgress !== null &&
    downloadProgress.total !== null &&
    downloadProgress.loaded >= downloadProgress.total;

  const canCancelDownload = !isCached && !isInitializing;

  return (
    <div className="fixed right-[16px] bottom-[16px] z-50 w-[340px] max-w-[calc(100vw-32px)]">
      <Card elevation="med">
        <VStack gap={2}>
          {hasKnownTotal && downloadProgress.total !== null ? (
            <ProgressBar
              value={downloadProgress.loaded}
              max={downloadProgress.total}
              label="正在下載本機模型…"
              hasValueLabel
              formatValueLabel={(value, max) =>
                `${(value / (1024 * 1024)).toFixed(1)} / ${formatMB(max)}`
              }
            />
          ) : (
            <ProgressBar
              isIndeterminate
              label={isInitializing ? "正在初始化本機模型…" : "正在準備本機模型…"}
            />
          )}
          {canCancelDownload && (
            <HStack justify="end">
              <Button label="取消下載" variant="ghost" size="sm" onClick={onCancel} />
            </HStack>
          )}
        </VStack>
      </Card>
    </div>
  );
}

function FloatingNoticeCard({
  title,
  description,
  actions,
}: {
  title: string;
  description: string;
  actions: ReactNode;
}) {
  const [isDismissed, setIsDismissed] = useState(false);

  if (isDismissed) {
    return null;
  }

  return (
    <div className="fixed top-[16px] right-[16px] z-50 w-[360px] max-w-[calc(100vw-32px)]">
      <Card elevation="med">
        <VStack gap={3}>
          <VStack gap={1}>
            <HStack justify="between" align="center" gap={2}>
              <HStack align="center" gap={2}>
                <StatusDot variant="error" label="錯誤" />
                <Text weight="bold">{title}</Text>
              </HStack>
              <IconButton
                label="關閉通知"
                icon={<Icon icon="close" />}
                variant="ghost"
                size="sm"
                onClick={() => setIsDismissed(true)}
              />
            </HStack>
            <Text size="sm" color="secondary">
              {description}
            </Text>
          </VStack>
          <HStack justify="end" gap={2}>
            {actions}
          </HStack>
        </VStack>
      </Card>
    </div>
  );
}

export function EmbeddingStatusNotice() {
  const {
    source,
    setSource,
    modelStatus,
    downloadProgress,
    isCached,
    error,
    loadLocalModel,
    cancelLoadLocalModel,
  } = useEmbedding();

  if (modelStatus === "loading") {
    return (
      <DownloadProgressCard
        downloadProgress={downloadProgress}
        isCached={isCached}
        onCancel={cancelLoadLocalModel}
      />
    );
  }

  if (source !== "local" || modelStatus !== "error") {
    return null;
  }

  return (
    <FloatingNoticeCard
      title="本機模型無法使用"
      description={error ?? "無法在本機載入模型，請重試或改用伺服器。"}
      actions={
        <>
          <Button
            label="改用伺服器"
            variant="ghost"
            size="sm"
            onClick={() => setSource("server")}
          />
          <Button
            label="重試"
            variant="secondary"
            size="sm"
            onClick={() => void loadLocalModel()}
          />
        </>
      }
    />
  );
}
