// What the "getting ready" screen shows, from the server's reported stages
// (see src/chemstock/launcher.py): init, start, backup, migrate, open.

const LABELS = {
  init: "ساختن پایگاه داده",
  start: "روشن کردن پایگاه داده",
  backup: "پشتیبان‌گیری از داده‌ها",
  migrate: "به‌روزرسانی ساختار پایگاه داده",
  open: "باز کردن میز کار",
};

/**
 * The steps in order, each {key, label, state, detail}; state is "done",
 * "current", "pending" or "failed". "Open" always comes last.
 */
export function startupSteps(startup) {
  const reported = (startup?.stages ?? []).filter(
    (stage) => stage.name !== "open",
  );
  const opening = (startup?.stages ?? []).some(
    (stage) => stage.name === "open",
  );
  const firstStart = reported.some((stage) => stage.name === "init");
  const steps = reported.length
    ? [...reported]
    : [{ name: "start", detail: null }];
  steps.push({ name: "open", detail: null });

  const currentIndex = startup?.ready
    ? steps.length
    : opening
      ? steps.length - 1
      : Math.max(reported.length - 1, 0);

  return steps.map((stage, index) => {
    let state = "pending";
    if (index < currentIndex) state = "done";
    else if (index === currentIndex)
      state = startup?.failed ? "failed" : "current";
    const label =
      stage.name === "migrate" && firstStart
        ? "آماده کردن جدول‌ها"
        : (LABELS[stage.name] ?? stage.name);
    return {
      key: `${stage.name}-${index}`,
      label,
      state,
      detail: stage.detail ?? null,
    };
  });
}

/** The heading and the line under it. */
export function startupText(startup) {
  const names = (startup?.stages ?? []).map((stage) => stage.name);
  if (startup?.failed) {
    return {
      title: "راه‌اندازی ناموفق بود",
      intro:
        "برنامه را ببندید و دوباره باز کنید. اگر باز هم نشد، فایل‌های پوشهٔ ChemStockData\\logs را برای پشتیبانی بفرستید.",
    };
  }
  if (names.includes("init")) {
    return {
      title: "در حال آماده‌سازی…",
      intro:
        "اولین اجرا: پایگاه داده ساخته می‌شود. این کار فقط یک بار انجام می‌شود.",
    };
  }
  if (names.includes("backup") || names.includes("migrate")) {
    return {
      title: "در حال آماده‌سازی…",
      intro:
        "نسخهٔ تازه نصب شده است. پیش از باز شدن، داده‌ها پشتیبان‌گیری و پایگاه داده به‌روز می‌شود.",
    };
  }
  return { title: "در حال آماده‌سازی…", intro: "چند لحظه صبر کنید." };
}

/** How full the flask is: the share of finished steps (0 to 1). */
export function startupLevel(steps) {
  const done = steps.filter((step) => step.state === "done").length;
  return Math.max(0.12, done / steps.length);
}

/** Release notes ("- item" lines) to a list of items. */
export function noteItems(notes) {
  return String(notes ?? "")
    .split("\n")
    .map((line) => line.replace(/^\s*[-*•]\s*/, "").trim())
    .filter(Boolean);
}
