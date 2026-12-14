import { defineTheme } from "@astryxdesign/core/theme";
import { neutralTheme } from "@astryxdesign/theme-neutral";

export const emotionSenseTheme = defineTheme({
  name: "emotionsense",
  extends: neutralTheme,
  typography: {
    scale: { base: 16, ratio: 1.25 },
  },
  components: {
    "slider-thumb": {
      base: {
        width: "26px",
        height: "12px",
        borderRadius: "999px",
        top: "calc(50% - 6px)",
      },
    },
    "slider-track": {
      base: {
        height: "4px",
        borderRadius: "2px",
      },
    },
  },
});
