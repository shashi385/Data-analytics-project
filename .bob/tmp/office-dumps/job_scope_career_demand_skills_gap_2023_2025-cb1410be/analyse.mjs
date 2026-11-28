import { readFileSync } from "fs";

const lines = readFileSync(
  "C:/Users/User/.bob/playground/.bob/tmp/office-dumps/job_scope_career_demand_skills_gap_2023_2025-cb1410be/data.txt",
  "utf8"
).trim().split("\n");

// ─── Sheet separators ────────────────────────────────────────────────────────
// data.txt groups rows by sheet; identify which sheet each line belongs to
let currentSheet = "";
const sheetData = { Job_Postings: [], Skills_Analysis: [], Career_Demand: [], Yearly_Summary: [] };

for (const rawLine of lines) {
  const line = rawLine.trim();
  if (!line) continue;

  // Detect sheet markers like "[/Job_Postings/row[1]]"
  const sheetMatch = line.match(/^\[\/([^/]+)\/row\[(\d+)\]\]/);
  if (sheetMatch) {
    currentSheet = sheetMatch[1];
    const rowNum = parseInt(sheetMatch[2]);

    const tabIdx = line.indexOf("\t");
    const cellPart = tabIdx === -1 ? "" : line.slice(tabIdx + 1);

    const record = {};
    for (const cell of cellPart.split("\t")) {
      const eqIdx = cell.indexOf("=");
      if (eqIdx === -1) continue;
      const key = cell.slice(0, eqIdx);
      const val = cell.slice(eqIdx + 1).trim();
      const col = key.replace(/\d+$/, "");
      record[col] = val;
    }
    record._rowNum = rowNum;

    if (sheetData[currentSheet]) {
      sheetData[currentSheet].push(record);
    }
  }
}

// ─── Helper ───────────────────────────────────────────────────────────────────
function buildRows(sheetName) {
  const rows = sheetData[sheetName];
  if (!rows.length) return { headers: {}, data: [] };
  const headerRow = rows[0];
  const headers = {};
  for (const [col, name] of Object.entries(headerRow)) {
    if (col !== "_rowNum") headers[col] = name;
  }
  const data = rows.slice(1);
  return { headers, data };
}

// ═══════════════════════════════════════════════════════════════════════════════
// 1. JOB_POSTINGS SHEET
// ═══════════════════════════════════════════════════════════════════════════════
const { headers: jpHeaders, data: jpData } = buildRows("Job_Postings");
console.log("\n════════════ JOB_POSTINGS COLUMN MAP ════════════");
console.log(JSON.stringify(jpHeaders, null, 2));
console.log("Total rows (incl. header):", sheetData["Job_Postings"].length);
console.log("Data rows:", jpData.length);

// Show first 3 rows
console.log("\nFirst 3 data rows:");
jpData.slice(0, 3).forEach((r, i) => {
  const out = {};
  for (const [col, name] of Object.entries(jpHeaders)) out[name] = r[col];
  console.log(`Row ${i + 2}:`, JSON.stringify(out));
});

// ─── Reverse header map (name → col letter) ───────────────────────────────
const revJP = {};
for (const [col, name] of Object.entries(jpHeaders)) revJP[name.trim()] = col;

// Identify columns by guessing common names
function findCol(headers, ...candidates) {
  for (const c of candidates) {
    if (headers[c] !== undefined) return c;
    for (const [col, name] of Object.entries(headers)) {
      if (name.toLowerCase().includes(c.toLowerCase())) return col;
    }
  }
  return null;
}

const revColJP = {};
for (const [col, name] of Object.entries(jpHeaders)) revColJP[name.trim().toLowerCase()] = col;

function getCol(keyword) {
  for (const [name, col] of Object.entries(revColJP)) {
    if (name.includes(keyword.toLowerCase())) return col;
  }
  return null;
}

const colJobID    = getCol("job_id")    || getCol("job id");
const colJobRole  = getCol("job_role")  || getCol("job role") || getCol("role");
const colSkills   = getCol("skill");
const colSalary   = getCol("salary");
const colYear     = getCol("year");
const colWorkMode = getCol("work_mode") || getCol("work mode") || getCol("workmode");
const colExpLevel = getCol("experience");
const colCompany  = getCol("company");
const colLocation = getCol("location");

console.log("\nIdentified columns:");
console.log({ colJobID, colJobRole, colSkills, colSalary, colYear, colWorkMode, colExpLevel, colCompany, colLocation });

// ─── BASIC STATS ──────────────────────────────────────────────────────────
const jobIDs = jpData.map(r => r[colJobID]).filter(Boolean);
const uniqueJobIDs = new Set(jobIDs);
const duplicateJobIDs = jobIDs.length - uniqueJobIDs.size;

console.log("\n════════════ BASIC STATS ════════════");
console.log("Total records:", jpData.length);
console.log("Unique Job IDs:", uniqueJobIDs.size);
console.log("Duplicate Job IDs:", duplicateJobIDs);

// Missing values per column
const missingCounts = {};
for (const [col, name] of Object.entries(jpHeaders)) {
  const missing = jpData.filter(r => !r[col] || r[col].trim() === "").length;
  if (missing > 0) missingCounts[name] = missing;
}
console.log("Missing values:", JSON.stringify(missingCounts));

// ─── SALARY STATS ─────────────────────────────────────────────────────────
const salaries = jpData
  .map(r => parseFloat((r[colSalary] || "").replace(/[^0-9.]/g, "")))
  .filter(v => !isNaN(v) && v > 0);

salaries.sort((a, b) => a - b);
const sumSal = salaries.reduce((a, b) => a + b, 0);
const avgSal = sumSal / salaries.length;
const minSal = salaries[0];
const maxSal = salaries[salaries.length - 1];
const midIdx = Math.floor(salaries.length / 2);
const medSal = salaries.length % 2 === 0
  ? (salaries[midIdx - 1] + salaries[midIdx]) / 2
  : salaries[midIdx];

console.log("\n════════════ SALARY KPIs ════════════");
console.log("Count:", salaries.length);
console.log("Average Salary:", avgSal.toFixed(2));
console.log("Min Salary:", minSal);
console.log("Max Salary:", maxSal);
console.log("Median Salary:", medSal.toFixed(2));
// Detect unit from raw values
const rawSalSample = jpData.slice(0, 5).map(r => r[colSalary]);
console.log("Sample salary values:", rawSalSample);

// ─── CAREER DEMAND BY JOB ROLE ────────────────────────────────────────────
const roleCounts = {};
const roleSalaries = {};
for (const r of jpData) {
  const role = (r[colJobRole] || "Unknown").trim();
  roleCounts[role] = (roleCounts[role] || 0) + 1;
  const sal = parseFloat((r[colSalary] || "").replace(/[^0-9.]/g, ""));
  if (!isNaN(sal) && sal > 0) {
    if (!roleSalaries[role]) roleSalaries[role] = [];
    roleSalaries[role].push(sal);
  }
}

const sortedRoles = Object.entries(roleCounts).sort((a, b) => b[1] - a[1]);
const totalPostings = jpData.length;

console.log("\n════════════ CAREER DEMAND BY JOB ROLE (Top 15) ════════════");
sortedRoles.slice(0, 15).forEach(([role, count], i) => {
  const pct = ((count / totalPostings) * 100).toFixed(2);
  const avgR = roleSalaries[role]
    ? (roleSalaries[role].reduce((a, b) => a + b, 0) / roleSalaries[role].length).toFixed(2)
    : "N/A";
  console.log(`${i + 1}. ${role}: ${count} postings (${pct}%) | Avg Salary: ${avgR}`);
});

console.log("\nLeast demanded (bottom 5):");
sortedRoles.slice(-5).forEach(([role, count]) => {
  console.log(`  ${role}: ${count}`);
});

// ─── YEAR-WISE DEMAND ─────────────────────────────────────────────────────
const yearCounts = {};
for (const r of jpData) {
  const yr = (r[colYear] || "").trim();
  if (yr) yearCounts[yr] = (yearCounts[yr] || 0) + 1;
}

console.log("\n════════════ YEAR-WISE JOB DEMAND ════════════");
const sortedYears = Object.entries(yearCounts).sort((a, b) => a[0].localeCompare(b[0]));
sortedYears.forEach(([yr, cnt]) => console.log(`  ${yr}: ${cnt}`));

// YoY growth
const yrKeys = sortedYears.map(x => x[0]);
for (let i = 1; i < yrKeys.length; i++) {
  const prev = yearCounts[yrKeys[i - 1]];
  const curr = yearCounts[yrKeys[i]];
  const growth = (((curr - prev) / prev) * 100).toFixed(2);
  console.log(`  Growth ${yrKeys[i - 1]}→${yrKeys[i]}: ${growth}%`);
}

// ─── SKILLS ANALYSIS ──────────────────────────────────────────────────────
const skillFreq = {};
let totalSkillInstances = 0;
for (const r of jpData) {
  const rawSkills = (r[colSkills] || "").trim();
  if (!rawSkills) continue;
  const skills = rawSkills.split(/[,;|/]/).map(s => s.trim()).filter(Boolean);
  for (const skill of skills) {
    const norm = skill.replace(/\s+/g, " ").trim();
    if (norm) {
      skillFreq[norm] = (skillFreq[norm] || 0) + 1;
      totalSkillInstances++;
    }
  }
}

const sortedSkills = Object.entries(skillFreq).sort((a, b) => b[1] - a[1]);

console.log("\n════════════ TOP 20 IN-DEMAND SKILLS ════════════");
console.log(`Total skill instances: ${totalSkillInstances}`);
sortedSkills.slice(0, 20).forEach(([skill, cnt], i) => {
  const pct = ((cnt / totalSkillInstances) * 100).toFixed(2);
  console.log(`${i + 1}. ${skill}: ${cnt} (${pct}%)`);
});

// ─── UNIQUE COUNTS ────────────────────────────────────────────────────────
const uniqueRoles    = new Set(jpData.map(r => (r[colJobRole] || "").trim()).filter(Boolean));
const uniqueSkillSet = new Set(Object.keys(skillFreq));
const uniqueLocations = colLocation ? new Set(jpData.map(r => (r[colLocation] || "").trim()).filter(Boolean)) : null;
const uniqueWorkModes = colWorkMode ? new Set(jpData.map(r => (r[colWorkMode] || "").trim()).filter(Boolean)) : null;
const uniqueExpLevels = colExpLevel ? new Set(jpData.map(r => (r[colExpLevel] || "").trim()).filter(Boolean)) : null;

console.log("\n════════════ UNIQUE COUNTS ════════════");
console.log("Unique Job Roles:", uniqueRoles.size, [...uniqueRoles]);
console.log("Unique Skills:", uniqueSkillSet.size);
if (uniqueLocations) console.log("Unique Locations:", uniqueLocations.size, [...uniqueLocations]);
if (uniqueWorkModes) console.log("Unique Work Modes:", uniqueWorkModes.size, [...uniqueWorkModes]);
if (uniqueExpLevels) console.log("Unique Experience Levels:", uniqueExpLevels.size, [...uniqueExpLevels]);

// ─── SKILLS ANALYSIS SHEET ────────────────────────────────────────────────
const { headers: saHeaders, data: saData } = buildRows("Skills_Analysis");
console.log("\n════════════ SKILLS_ANALYSIS SHEET ════════════");
console.log("Columns:", JSON.stringify(saHeaders));
saData.slice(0, 5).forEach((r, i) => {
  const out = {};
  for (const [col, name] of Object.entries(saHeaders)) out[name] = r[col];
  console.log(`Row ${i + 2}:`, JSON.stringify(out));
});

// ─── CAREER_DEMAND SHEET ──────────────────────────────────────────────────
const { headers: cdHeaders, data: cdData } = buildRows("Career_Demand");
console.log("\n════════════ CAREER_DEMAND SHEET ════════════");
console.log("Columns:", JSON.stringify(cdHeaders));
cdData.slice(0, 5).forEach((r, i) => {
  const out = {};
  for (const [col, name] of Object.entries(cdHeaders)) out[name] = r[col];
  console.log(`Row ${i + 2}:`, JSON.stringify(out));
});

// ─── YEARLY_SUMMARY SHEET ─────────────────────────────────────────────────
const { headers: ysHeaders, data: ysData } = buildRows("Yearly_Summary");
console.log("\n════════════ YEARLY_SUMMARY SHEET ════════════");
console.log("Columns:", JSON.stringify(ysHeaders));
ysData.forEach((r, i) => {
  const out = {};
  for (const [col, name] of Object.entries(ysHeaders)) out[name] = r[col];
  console.log(`Row ${i + 2}:`, JSON.stringify(out));
});

// ─── AVG SALARY BY ROLE ───────────────────────────────────────────────────
console.log("\n════════════ AVG SALARY BY JOB ROLE ════════════");
const avgSalByRole = Object.entries(roleSalaries)
  .map(([role, sals]) => ({
    role,
    count: roleCounts[role],
    avg: (sals.reduce((a, b) => a + b, 0) / sals.length)
  }))
  .sort((a, b) => b.avg - a.avg);

avgSalByRole.forEach((entry, i) => {
  console.log(`${i + 1}. ${entry.role}: ${entry.avg.toFixed(2)} (${entry.count} postings)`);
});

// ─── YEAR+ROLE CROSS ──────────────────────────────────────────────────────
if (colYear && colJobRole) {
  const yearRoleCounts = {};
  for (const r of jpData) {
    const yr = (r[colYear] || "").trim();
    const role = (r[colJobRole] || "").trim();
    if (yr && role) {
      const key = `${yr}||${role}`;
      yearRoleCounts[key] = (yearRoleCounts[key] || 0) + 1;
    }
  }
  console.log("\n════════════ YEAR × ROLE DEMAND (Top 20) ════════════");
  Object.entries(yearRoleCounts)
    .sort((a, b) => b[1] - a[1])
    .slice(0, 20)
    .forEach(([key, cnt]) => {
      const [yr, role] = key.split("||");
      console.log(`  ${yr} | ${role}: ${cnt}`);
    });
}

// ─── READ_ME SHEET ────────────────────────────────────────────────────────
const { headers: rmHeaders, data: rmData } = buildRows("Read_Me");
console.log("\n════════════ READ_ME SHEET ════════════");
rmData.forEach((r, i) => {
  for (const [col, val] of Object.entries(r)) {
    if (col !== "_rowNum" && val) console.log(`  ${val}`);
  }
});

console.log("\n✅ Analysis complete.");
