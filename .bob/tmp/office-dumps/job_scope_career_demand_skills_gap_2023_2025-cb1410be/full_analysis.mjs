import { readFileSync } from "fs";

const DATA = "C:/Users/User/.bob/playground/.bob/tmp/office-dumps/job_scope_career_demand_skills_gap_2023_2025-cb1410be/data.txt";
const lines = readFileSync(DATA, "utf8").trim().split("\n");

function parseSheet(lines, sheetName) {
  const sheetLines = lines.filter(l => l.includes(`/${sheetName}/row[`));
  const colMap = {};
  const rows = [];
  for (const line of sheetLines) {
    const tabIdx = line.indexOf("\t");
    if (tabIdx === -1) continue;
    const header = line.slice(0, tabIdx);
    const cellPart = line.slice(tabIdx + 1);
    const rowMatch = header.match(/row\[(\d+)\]/);
    if (!rowMatch) continue;
    const rowNum = parseInt(rowMatch[1]);
    const record = {};
    for (const cell of cellPart.split("\t")) {
      const eqIdx = cell.indexOf("=");
      if (eqIdx === -1) continue;
      const key = cell.slice(0, eqIdx);
      const val = cell.slice(eqIdx + 1).trim();
      const col = key.replace(/\d+$/, "");
      record[col] = val;
    }
    if (rowNum === 1) {
      for (const [col, name] of Object.entries(record)) colMap[col] = name;
      continue;
    }
    rows.push(Object.fromEntries(Object.entries(record).map(([k, v]) => [colMap[k] || k, v])));
  }
  return { colMap, rows };
}

const { rows: jp } = parseSheet(lines, "Job_Postings");
const { rows: sa } = parseSheet(lines, "Skills_Analysis");
const { rows: cd } = parseSheet(lines, "Career_Demand");
const { rows: ys } = parseSheet(lines, "Yearly_Summary");

// =====================================================
// SECTION 1: DATASET OVERVIEW
// =====================================================
console.log("\n========== SECTION 1: DATASET OVERVIEW ==========");
console.log(`Total Job Postings rows: ${jp.length}`);
console.log(`Total Skills Analysis rows: ${sa.length}`);
console.log(`Total Career Demand rows: ${cd.length}`);
console.log(`Total Yearly Summary rows: ${ys.length}`);

// Check missing values in Job_Postings
const jpCols = ["Posting_Date","Year","Month","Job_Role","Industry","Location","Work_Mode",
  "Experience_Level","Required_Experience_Years","Education_Requirement","Required_Skills",
  "Primary_Skill","Salary_Min_LPA","Salary_Max_LPA","Company","Vacancies"];

const missingCounts = {};
for (const col of jpCols) {
  missingCounts[col] = jp.filter(r => !r[col] || r[col] === "").length;
}
console.log("\nMissing values per column:");
for (const [col, cnt] of Object.entries(missingCounts)) {
  if (cnt > 0) console.log(`  ${col}: ${cnt}`);
}
const totalMissing = Object.values(missingCounts).reduce((a, b) => a + b, 0);
if (totalMissing === 0) console.log("  None — dataset is complete with no missing values.");

// Check duplicates (by all fields)
const seen = new Set();
let dupeCount = 0;
for (const r of jp) {
  const key = JSON.stringify(r);
  if (seen.has(key)) dupeCount++;
  else seen.add(key);
}
console.log(`Duplicate rows: ${dupeCount}`);

// Unique values summary
const uniqueRoles = [...new Set(jp.map(r => r.Job_Role))];
const uniqueYears = [...new Set(jp.map(r => r.Year))].sort();
const uniqueWorkModes = [...new Set(jp.map(r => r.Work_Mode))];
const uniqueExpLevels = [...new Set(jp.map(r => r.Experience_Level))];
const uniqueIndustries = [...new Set(jp.map(r => r.Industry))];
const uniqueLocations = [...new Set(jp.map(r => r.Location))];
const uniqueCompanies = [...new Set(jp.map(r => r.Company))];

console.log(`\nUnique Job Roles: ${uniqueRoles.length}`);
console.log(`Years covered: ${uniqueYears.join(", ")}`);
console.log(`Work Modes: ${uniqueWorkModes.join(", ")}`);
console.log(`Experience Levels: ${uniqueExpLevels.join(", ")}`);
console.log(`Unique Industries: ${uniqueIndustries.length}`);
console.log(`Unique Locations: ${uniqueLocations.length} → ${uniqueLocations.join(", ")}`);
console.log(`Unique Companies: ${uniqueCompanies.length}`);

// =====================================================
// SECTION 2: DATA CLEANING
// =====================================================
console.log("\n========== SECTION 2: DATA CLEANING ==========");

// Clean & prepare data
const cleaned = jp.map(r => ({
  ...r,
  Year: parseInt(r.Year),
  Salary_Min_LPA: parseFloat(r.Salary_Min_LPA) || 0,
  Salary_Max_LPA: parseFloat(r.Salary_Max_LPA) || 0,
  Salary_Avg_LPA: (parseFloat(r.Salary_Min_LPA) + parseFloat(r.Salary_Max_LPA)) / 2,
  Vacancies: parseInt(r.Vacancies) || 0,
  Required_Experience_Years: parseInt(r.Required_Experience_Years) || 0,
  Job_Role: r.Job_Role?.trim(),
  Work_Mode: r.Work_Mode?.trim(),
  Experience_Level: r.Experience_Level?.trim(),
  Location: r.Location?.trim(),
  Industry: r.Industry?.trim(),
}));

// Validate salary ranges
const negSalary = cleaned.filter(r => r.Salary_Min_LPA < 0 || r.Salary_Max_LPA < 0).length;
const invRange = cleaned.filter(r => r.Salary_Min_LPA > r.Salary_Max_LPA).length;
const zeroSalary = cleaned.filter(r => r.Salary_Min_LPA === 0 && r.Salary_Max_LPA === 0).length;
console.log(`Negative salaries: ${negSalary}`);
console.log(`Invalid salary ranges (min > max): ${invRange}`);
console.log(`Zero salary rows: ${zeroSalary}`);
console.log(`Data cleaning complete. ${cleaned.length} valid records ready.`);

// =====================================================
// SECTION 3: CAREER DEMAND BY JOB ROLE
// =====================================================
console.log("\n========== SECTION 3: CAREER DEMAND BY JOB ROLE ==========");

const roleDemand = {};
for (const r of cleaned) {
  roleDemand[r.Job_Role] = (roleDemand[r.Job_Role] || 0) + 1;
}
const totalPostings = cleaned.length;
const roleDemandArr = Object.entries(roleDemand)
  .map(([role, count]) => ({ role, count, pct: ((count / totalPostings) * 100).toFixed(2) }))
  .sort((a, b) => b.count - a.count);

console.log(`\nTop 10 Most Demanded Job Roles:`);
roleDemandArr.slice(0, 10).forEach((r, i) =>
  console.log(`  ${i + 1}. ${r.role}: ${r.count} postings (${r.pct}%)`));

console.log(`\nLeast Demanded Job Roles (Bottom 5):`);
roleDemandArr.slice(-5).reverse().forEach((r, i) =>
  console.log(`  ${i + 1}. ${r.role}: ${r.count} postings (${r.pct}%)`));

// Also from Career_Demand sheet (pre-aggregated)
const cdSorted = [...cd].sort((a, b) => parseInt(b.Job_Postings) - parseInt(a.Job_Postings));
console.log(`\nAll Job Roles by Demand (from Career_Demand sheet):`);
cdSorted.forEach((r, i) => console.log(`  ${i + 1}. ${r.Job_Role}: ${r.Job_Postings} postings, Avg Min Sal: ${parseFloat(r.Average_Min_Salary_LPA).toFixed(2)} LPA, Avg Max Sal: ${parseFloat(r.Average_Max_Salary_LPA).toFixed(2)} LPA, Vacancies: ${r.Total_Vacancies}`));

// =====================================================
// SECTION 4: AVERAGE SALARY COMPARISON BY JOB ROLE
// =====================================================
console.log("\n========== SECTION 4: AVERAGE SALARY BY JOB ROLE ==========");

const salaryByRole = {};
for (const r of cleaned) {
  if (!salaryByRole[r.Job_Role]) salaryByRole[r.Job_Role] = [];
  salaryByRole[r.Job_Role].push(r.Salary_Avg_LPA);
}
const salaryRoleArr = Object.entries(salaryByRole).map(([role, vals]) => ({
  role,
  avg: vals.reduce((a, b) => a + b, 0) / vals.length,
  min: Math.min(...vals),
  max: Math.max(...vals),
  count: vals.length
})).sort((a, b) => b.avg - a.avg);

console.log("Average Salary by Job Role (sorted by avg):");
salaryRoleArr.forEach((r, i) =>
  console.log(`  ${i + 1}. ${r.role}: Avg ${r.avg.toFixed(2)} LPA (Range: ${r.min.toFixed(2)}–${r.max.toFixed(2)} LPA, ${r.count} postings)`));

console.log(`\nHighest-Paying Role: ${salaryRoleArr[0].role} @ ${salaryRoleArr[0].avg.toFixed(2)} LPA`);
console.log(`Lowest-Paying Role: ${salaryRoleArr[salaryRoleArr.length - 1].role} @ ${salaryRoleArr[salaryRoleArr.length - 1].avg.toFixed(2)} LPA`);

// =====================================================
// SECTION 5: OVERALL SALARY KPIs
// =====================================================
console.log("\n========== SECTION 5: OVERALL SALARY KPIs ==========");

const allAvgSalaries = cleaned.map(r => r.Salary_Avg_LPA).sort((a, b) => a - b);
const overallAvg = allAvgSalaries.reduce((a, b) => a + b, 0) / allAvgSalaries.length;
const overallMin = Math.min(...cleaned.map(r => r.Salary_Min_LPA));
const overallMax = Math.max(...cleaned.map(r => r.Salary_Max_LPA));
const mid = Math.floor(allAvgSalaries.length / 2);
const median = allAvgSalaries.length % 2 === 0
  ? (allAvgSalaries[mid - 1] + allAvgSalaries[mid]) / 2
  : allAvgSalaries[mid];

console.log(`Overall Average Salary: ${overallAvg.toFixed(2)} LPA`);
console.log(`Highest Salary (Max): ${overallMax.toFixed(2)} LPA`);
console.log(`Lowest Salary (Min): ${overallMin.toFixed(2)} LPA`);
console.log(`Median Salary: ${median.toFixed(2)} LPA`);
console.log(`Salary Unit: LPA (Lakhs Per Annum — INR)`);

// =====================================================
// SECTION 6: TOP 10 MOST IN-DEMAND SKILLS
// =====================================================
console.log("\n========== SECTION 6: TOP 10 MOST IN-DEMAND SKILLS ==========");

// Method 1: From Required_Skills column in Job_Postings
const skillFreq = {};
for (const r of cleaned) {
  if (!r.Required_Skills) continue;
  const skills = r.Required_Skills.split(",").map(s => s.trim()).filter(Boolean);
  for (const skill of skills) {
    skillFreq[skill] = (skillFreq[skill] || 0) + 1;
  }
}
const totalSkillMentions = Object.values(skillFreq).reduce((a, b) => a + b, 0);
const skillArr = Object.entries(skillFreq)
  .map(([skill, count]) => ({ skill, count, pct: ((count / totalPostings) * 100).toFixed(2) }))
  .sort((a, b) => b.count - a.count);

console.log(`\nTotal unique skills extracted: ${skillArr.length}`);
console.log(`Total skill mentions across all postings: ${totalSkillMentions}`);
console.log(`Denominator for % = total job postings (${totalPostings})\n`);
console.log("Top 10 Most In-Demand Skills (from Job_Postings):");
skillArr.slice(0, 10).forEach((s, i) =>
  console.log(`  ${i + 1}. ${s.skill}: ${s.count} postings (${s.pct}% of all postings)`));

// Method 2: From Skills_Analysis sheet (pre-computed)
const saTop10 = [...sa].sort((a, b) => parseInt(b.Job_Postings_Requiring_Skill) - parseInt(a.Job_Postings_Requiring_Skill)).slice(0, 10);
console.log("\nTop 10 Skills from Skills_Analysis sheet:");
saTop10.forEach((s, i) =>
  console.log(`  ${i + 1}. ${s.Skill}: ${s.Job_Postings_Requiring_Skill} postings (${s["Share_of_Yearly_Postings_%"]}% share)`));

// =====================================================
// SECTION 7: TOTAL JOB POSTINGS / JOB_ID COUNT
// =====================================================
console.log("\n========== SECTION 7: TOTAL JOB POSTINGS ==========");

const totalVacancies = cleaned.reduce((a, r) => a + r.Vacancies, 0);
const uniqueJobRoles = new Set(cleaned.map(r => r.Job_Role)).size;
const uniqueCompaniesCount = new Set(cleaned.map(r => r.Company)).size;
const uniqueLocationsCount = new Set(cleaned.map(r => r.Location)).size;
const uniqueIndustriesCount = new Set(cleaned.map(r => r.Industry)).size;

console.log(`Total Job Postings (rows): ${totalPostings}`);
console.log(`Total Job Vacancies: ${totalVacancies}`);
console.log(`Unique Job Roles: ${uniqueJobRoles}`);
console.log(`Unique Companies: ${uniqueCompaniesCount}`);
console.log(`Unique Locations: ${uniqueLocationsCount}`);
console.log(`Unique Industries: ${uniqueIndustriesCount}`);

// By Work Mode
const byWorkMode = {};
for (const r of cleaned) byWorkMode[r.Work_Mode] = (byWorkMode[r.Work_Mode] || 0) + 1;
console.log("\nBy Work Mode:");
Object.entries(byWorkMode).sort((a,b)=>b[1]-a[1]).forEach(([k,v]) => console.log(`  ${k}: ${v} postings (${((v/totalPostings)*100).toFixed(1)}%)`));

// By Experience Level
const byExpLevel = {};
for (const r of cleaned) byExpLevel[r.Experience_Level] = (byExpLevel[r.Experience_Level] || 0) + 1;
console.log("\nBy Experience Level:");
Object.entries(byExpLevel).sort((a,b)=>b[1]-a[1]).forEach(([k,v]) => console.log(`  ${k}: ${v} postings (${((v/totalPostings)*100).toFixed(1)}%)`));

// =====================================================
// SECTION 8: YEAR-WISE JOB DEMAND TRENDS 2023-2025
// =====================================================
console.log("\n========== SECTION 8: YEAR-WISE TRENDS (2023–2025) ==========");

const byYear = { 2023: { postings: 0, vacancies: 0, salaries: [] },
                 2024: { postings: 0, vacancies: 0, salaries: [] },
                 2025: { postings: 0, vacancies: 0, salaries: [] } };
for (const r of cleaned) {
  const y = r.Year;
  if (!byYear[y]) continue;
  byYear[y].postings++;
  byYear[y].vacancies += r.Vacancies;
  byYear[y].salaries.push(r.Salary_Avg_LPA);
}

console.log("Year | Postings | Vacancies | Avg Salary LPA");
for (const [yr, d] of Object.entries(byYear)) {
  const avgSal = d.salaries.length ? (d.salaries.reduce((a,b)=>a+b,0)/d.salaries.length).toFixed(2) : "N/A";
  console.log(`${yr}  | ${d.postings.toString().padStart(8)} | ${d.vacancies.toString().padStart(9)} | ${avgSal}`);
}

// From Yearly_Summary sheet
console.log("\nFrom Yearly_Summary sheet:");
const yearLabels = ["2023","2024","2025"];
ys.forEach((r, i) => console.log(
  `${yearLabels[i]}: Postings=${r.Total_Job_Postings}, Vacancies=${r.Total_Vacancies}, Avg Min Sal=${parseFloat(r.Average_Min_Salary_LPA).toFixed(2)} LPA, Avg Max Sal=${parseFloat(r.Average_Max_Salary_LPA).toFixed(2)} LPA`
));

// Year-wise top role per year
console.log("\nTop Job Role per Year:");
for (const yr of [2023, 2024, 2025]) {
  const yrRows = cleaned.filter(r => r.Year === yr);
  const yrRoles = {};
  for (const r of yrRows) yrRoles[r.Job_Role] = (yrRoles[r.Job_Role] || 0) + 1;
  const top = Object.entries(yrRoles).sort((a,b)=>b[1]-a[1])[0];
  console.log(`  ${yr}: ${top[0]} (${top[1]} postings)`);
}

// Year-wise Work Mode breakdown
console.log("\nWork Mode by Year:");
for (const yr of [2023, 2024, 2025]) {
  const yrRows = cleaned.filter(r => r.Year === yr);
  const wm = {};
  for (const r of yrRows) wm[r.Work_Mode] = (wm[r.Work_Mode] || 0) + 1;
  console.log(`  ${yr}: ` + Object.entries(wm).sort((a,b)=>b[1]-a[1]).map(([k,v])=>`${k}=${v}`).join(", "));
}

// =====================================================
// SECTION 9: INDUSTRY BREAKDOWN
// =====================================================
console.log("\n========== SECTION 9: INDUSTRY BREAKDOWN ==========");
const byIndustry = {};
for (const r of cleaned) byIndustry[r.Industry] = (byIndustry[r.Industry] || 0) + 1;
Object.entries(byIndustry).sort((a,b)=>b[1]-a[1]).forEach(([k,v]) =>
  console.log(`  ${k}: ${v} (${((v/totalPostings)*100).toFixed(1)}%)`));

// =====================================================
// SECTION 10: LOCATION BREAKDOWN
// =====================================================
console.log("\n========== SECTION 10: LOCATION BREAKDOWN ==========");
const byLocation = {};
for (const r of cleaned) byLocation[r.Location] = (byLocation[r.Location] || 0) + 1;
Object.entries(byLocation).sort((a,b)=>b[1]-a[1]).forEach(([k,v]) =>
  console.log(`  ${k}: ${v} (${((v/totalPostings)*100).toFixed(1)}%)`));

// =====================================================
// EXPORT ALL DATA AS JSON for chart building
// =====================================================
const output = {
  overview: {
    totalPostings, totalVacancies, uniqueJobRoles, uniqueCompaniesCount,
    uniqueLocationsCount, uniqueIndustriesCount
  },
  salaryKPIs: {
    overallAvg: +overallAvg.toFixed(2),
    overallMax: +overallMax.toFixed(2),
    overallMin: +overallMin.toFixed(2),
    median: +median.toFixed(2)
  },
  roleDemand: roleDemandArr,
  salaryByRole: salaryRoleArr.map(r => ({ ...r, avg: +r.avg.toFixed(2) })),
  skillsTop20: skillArr.slice(0, 20),
  skillsFromSheet: saTop10,
  yearlyTrends: yearLabels.map((yr, i) => ({
    year: yr,
    postings: byYear[parseInt(yr)].postings,
    vacancies: byYear[parseInt(yr)].vacancies,
    avgSalary: +(byYear[parseInt(yr)].salaries.reduce((a,b)=>a+b,0)/byYear[parseInt(yr)].salaries.length).toFixed(2),
    avgMinSal: +parseFloat(ys[i]?.Average_Min_Salary_LPA || 0).toFixed(2),
    avgMaxSal: +parseFloat(ys[i]?.Average_Max_Salary_LPA || 0).toFixed(2)
  })),
  workMode: Object.entries(byWorkMode).sort((a,b)=>b[1]-a[1]).map(([k,v])=>({mode:k,count:v,pct:+((v/totalPostings)*100).toFixed(1)})),
  expLevel: Object.entries(byExpLevel).sort((a,b)=>b[1]-a[1]).map(([k,v])=>({level:k,count:v,pct:+((v/totalPostings)*100).toFixed(1)})),
  industry: Object.entries(byIndustry).sort((a,b)=>b[1]-a[1]).map(([k,v])=>({industry:k,count:v,pct:+((v/totalPostings)*100).toFixed(1)})),
  location: Object.entries(byLocation).sort((a,b)=>b[1]-a[1]).map(([k,v])=>({location:k,count:v,pct:+((v/totalPostings)*100).toFixed(1)})),
  careerDemandSheet: cdSorted
};

import { writeFileSync } from "fs";
writeFileSync(
  "C:/Users/User/.bob/playground/.bob/tmp/office-dumps/job_scope_career_demand_skills_gap_2023_2025-cb1410be/analytics_output.json",
  JSON.stringify(output, null, 2)
);
console.log("\n✅ analytics_output.json written successfully.");
