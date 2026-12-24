import { describe, expect, it, vi } from "vitest";
import { render } from "vitest-browser-react";

import { PasteDialogueDialog } from "./PasteDialogueDialog";

describe("PasteDialogueDialog", () => {
  it("should enable the import button only after text is entered", async () => {
    const screen = await render(
      <PasteDialogueDialog isOpen onOpenChange={vi.fn()} onImport={vi.fn()} />,
    );
    const importButton = screen.getByRole("button", { name: "匯入" });

    await expect.element(importButton).toBeDisabled();

    await screen.getByRole("textbox", { name: "對話內容" }).fill("A：你好");

    await expect.element(importButton).toBeEnabled();
  });

  it("should import parsed turns and close the dialog", async () => {
    const onImport = vi.fn();
    const onOpenChange = vi.fn();
    const screen = await render(
      <PasteDialogueDialog isOpen onOpenChange={onOpenChange} onImport={onImport} />,
    );

    await screen.getByRole("textbox", { name: "對話內容" }).fill("A：你好\nB：嗨");
    await screen.getByRole("button", { name: "匯入" }).click();

    expect(onImport).toHaveBeenCalledWith([
      { speaker: "A", text: "你好" },
      { speaker: "B", text: "嗨" },
    ]);
    expect(onOpenChange).toHaveBeenCalledWith(false);
  });

  it("should show error and stay open when the format is invalid", async () => {
    const onImport = vi.fn();
    const onOpenChange = vi.fn();
    const screen = await render(
      <PasteDialogueDialog isOpen onOpenChange={onOpenChange} onImport={onImport} />,
    );
    const textbox = screen.getByRole("textbox", { name: "對話內容" });

    await textbox.fill("A");
    await screen.getByRole("button", { name: "匯入" }).click();

    await expect.element(textbox).toBeInvalid();
    expect(onImport).not.toHaveBeenCalled();
    expect(onOpenChange).not.toHaveBeenCalled();
  });

  it("should close without importing when canceled", async () => {
    const onImport = vi.fn();
    const onOpenChange = vi.fn();
    const screen = await render(
      <PasteDialogueDialog isOpen onOpenChange={onOpenChange} onImport={onImport} />,
    );

    await screen.getByRole("textbox", { name: "對話內容" }).fill("A：你好");
    await screen.getByRole("button", { name: "取消" }).click();

    expect(onImport).not.toHaveBeenCalled();
    expect(onOpenChange).toHaveBeenCalledWith(false);
  });
});
