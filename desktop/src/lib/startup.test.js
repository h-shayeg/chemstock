import { describe, expect, it } from "vitest";
import {
  noteItems,
  startupLevel,
  startupSteps,
  startupText,
} from "./startup.js";

const stage = (name, detail = null) => ({ name, detail });
const states = (steps) => steps.map((step) => [step.label, step.state]);

describe("startupSteps", () => {
  it("shows the database starting before anything is reported", () => {
    expect(states(startupSteps(null))).toEqual([
      ["روشن کردن پایگاه داده", "current"],
      ["باز کردن میز کار", "pending"],
    ]);
  });

  it("after an update: backup and database change, with the backup file", () => {
    const steps = startupSteps({
      stages: [
        stage("start"),
        stage("backup", "backups\\chemstock_x.dump"),
        stage("migrate"),
      ],
      ready: false,
      failed: false,
    });
    expect(states(steps)).toEqual([
      ["روشن کردن پایگاه داده", "done"],
      ["پشتیبان‌گیری از داده‌ها", "done"],
      ["به‌روزرسانی ساختار پایگاه داده", "current"],
      ["باز کردن میز کار", "pending"],
    ]);
    expect(steps[1].detail).toBe("backups\\chemstock_x.dump");
  });

  it("on the first start the migration creates the tables", () => {
    const steps = startupSteps({
      stages: [stage("init"), stage("start"), stage("migrate"), stage("open")],
      ready: false,
      failed: false,
    });
    expect(states(steps)).toEqual([
      ["ساختن پایگاه داده", "done"],
      ["روشن کردن پایگاه داده", "done"],
      ["آماده کردن جدول‌ها", "done"],
      ["باز کردن میز کار", "current"],
    ]);
  });

  it("marks every step done when ready, and the current one when failed", () => {
    const ready = startupSteps({
      stages: [stage("start"), stage("open")],
      ready: true,
    });
    expect(ready.every((step) => step.state === "done")).toBe(true);
    const failed = startupSteps({
      stages: [stage("start")],
      ready: false,
      failed: true,
    });
    expect(failed[0].state).toBe("failed");
  });
});

describe("startupText and startupLevel", () => {
  it("explains the first start, an update and a failure", () => {
    expect(startupText({ stages: [stage("init")] }).intro).toContain(
      "اولین اجرا",
    );
    expect(
      startupText({ stages: [stage("start"), stage("backup")] }).intro,
    ).toContain("نسخهٔ تازه");
    expect(startupText({ stages: [], failed: true }).title).toBe(
      "راه‌اندازی ناموفق بود",
    );
  });

  it("fills the flask with the finished share, never empty", () => {
    expect(startupLevel([{ state: "done" }, { state: "current" }])).toBe(0.5);
    expect(startupLevel([{ state: "current" }, { state: "pending" }])).toBe(
      0.12,
    );
  });
});

describe("noteItems", () => {
  it("turns release notes into list items", () => {
    expect(noteItems("- پشتیبان خودکار\n* صفحهٔ آماده‌سازی\n\n")).toEqual([
      "پشتیبان خودکار",
      "صفحهٔ آماده‌سازی",
    ]);
    expect(noteItems(null)).toEqual([]);
  });
});
