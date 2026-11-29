import { Button } from "@astryxdesign/core/Button";
import { Dialog, DialogHeader } from "@astryxdesign/core/Dialog";
import { HStack } from "@astryxdesign/core/HStack";
import { Layout, LayoutContent, LayoutFooter } from "@astryxdesign/core/Layout";
import { TextArea } from "@astryxdesign/core/TextArea";
import { useState } from "react";

import { parseDialogue } from "../utils/parseDialogue";

type PasteDialogueDialogProps = {
  isOpen: boolean;
  onOpenChange: (isOpen: boolean) => void;
  onImport: (turns: { speaker: string; text: string }[]) => void;
};

export function PasteDialogueDialog({ isOpen, onOpenChange, onImport }: PasteDialogueDialogProps) {
  const [source, setSource] = useState("");
  const [error, setError] = useState<string | null>(null);

  function handleClose() {
    setSource("");
    setError(null);
    onOpenChange(false);
  }

  function handleImport() {
    try {
      const turns = parseDialogue(source);
      onImport(turns);
      handleClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : "解析失敗，請確認格式");
    }
  }

  return (
    <Dialog
      isOpen={isOpen}
      onOpenChange={(open) => {
        if (!open) handleClose();
      }}
      purpose="form"
      width={640}
    >
      <Layout
        header={
          <DialogHeader
            title="貼上對話"
            onOpenChange={(open) => {
              if (!open) handleClose();
            }}
          />
        }
        content={
          <LayoutContent>
            <TextArea
              label="對話內容"
              description="每行一則發言，格式為「說話者：內容」（全形或半形冒號皆可）。匯入後會覆蓋目前列表。"
              placeholder={"A：今天過得怎麼樣？\nB：還不錯，剛完成一個專案！"}
              value={source}
              onChange={(value) => {
                setSource(value);
                setError(null);
              }}
              status={error ? { type: "error", message: error } : undefined}
              rows={8}
              width="100%"
            />
          </LayoutContent>
        }
        footer={
          <LayoutFooter>
            <HStack gap={2} justify="end">
              <Button label="取消" variant="ghost" onClick={handleClose} />
              <Button
                label="匯入"
                variant="primary"
                isDisabled={!source.trim()}
                onClick={handleImport}
              />
            </HStack>
          </LayoutFooter>
        }
      />
    </Dialog>
  );
}
