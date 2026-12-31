import fs from "node:fs/promises";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { Presentation, PresentationFile } from "@oai/artifact-tool";

const skillDir = "C:/Users/nhan/.codex/plugins/cache/openai-primary-runtime/presentations/26.1130.10127/skills/presentations";
const workspaceDir = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const outputDir = path.join(workspaceDir, "submission");
const buildDir = path.join(workspaceDir, ".presentation-build");
const finalPath = path.join(outputDir, "CreditPulse_Sentinel_Proposal_TeamDTA_Final.pptx");
const draftPath = path.join(buildDir, "candidate.pptx");
const fontPolicy = { basis: "user_request", families: ["Open Sans", "Open Sans Bold", "Poppins Semi-Bold"],
  requestQuote: "làm ppt giống style phông chữ và cách chuyển động, cảnh như này.",
  scriptFonts: { ea: "Microsoft YaHei" } };
const { finalizePresentation } = await import(pathToFileURL(
  path.join(skillDir, "container_tools/artifact_tool_utils.mjs"),
).href);

await fs.mkdir(buildDir, { recursive: true });
await fs.mkdir(outputDir, { recursive: true });
const C = {
  navy: "#172A45", navy2: "#26456B", blue: "#5799F6", cyan: "#78B1FF",
  ink: "#1B2B43", muted: "#536982", pale: "#EEF4FC", paleBlue: "#DCEBFF",
  white: "#FFFFFF", orange: "#E98B3A", red: "#B84545", green: "#3F8C78", line: "#D1DFEF",
};
const p = Presentation.create({ slideSize: { width: 1280, height: 720 } });
const zhTitles = {
  "Credit risk signals need a reviewable path to action": "让信用风险信号形成可复核的行动路径",
  "The pipeline separates language tasks from risk decisions": "将语言任务与风险决策明确分离",
  "Three synthetic cases exercise different failure modes": "三个合成案例检验不同失效情形",
  "Safety controls keep recommendations reviewable": "安全控制让建议可审查、可追责",
  "The prototype is testable, but its benchmark is synthetic": "原型可复现测试，但基准数据为合成数据",
  "Pilot first: validate the workflow before production": "先做试点，验证工作流后再进入生产",
  "Value and delivery: pilot first, scale only on evidence": "业务价值与落地：先试点，再依据证据扩展",
  "Team and competition details": "参赛团队与赛事信息",
};

function rect(slide, x, y, w, h, fill, opts = {}) {
  return slide.shapes.add({ geometry: opts.round ? "roundRect" : "rect", name: opts.name,
    position: { left: x, top: y, width: w, height: h }, fill,
    line: { style: "solid", fill: opts.stroke ?? "none", width: opts.stroke ? (opts.strokeWidth ?? 1) : 0 },
    ...(opts.radius ? { borderRadius: opts.radius } : {}) });
}
function text(slide, value, x, y, w, h, size, color = C.ink, opts = {}) {
  const s = slide.shapes.add({ geometry: "textbox", name: opts.name,
    position: { left: x, top: y, width: w, height: h }, fill: "none",
    line: { style: "solid", fill: "none", width: 0 } });
  s.text = value;
  const family = opts.display ? "Poppins Semi-Bold" : (opts.bold ? "Open Sans Bold" : "Open Sans");
  s.text.style = { fontFamily: family, fontSize: `${size}pt`, color, bold: !!opts.bold,
    alignment: opts.align ?? "left", verticalAlignment: opts.valign ?? "middle",
    insets: { left: 0, right: 0, top: 0, bottom: 0 }, wrap: true };
  return s;
}
function bullet(slide, value, x, y, w, color = C.ink) {
  rect(slide, x, y + 10, 8, 8, C.cyan, { round: true });
  text(slide, value, x + 22, y, w - 22, 40, 17, color, { valign: "top" });
}
function base(title, kicker = "CREDITPULSE SENTINEL") {
  const slide = p.slides.add();
  slide.background.fill = C.white;
  rect(slide, 0, 0, 8, 720, C.blue);
  // Eight-point mark and restrained blue header follow the supplied finance-deck style.
  rect(slide, 38, 36, 8, 8, C.blue, { round: true });
  rect(slide, 41, 29, 2, 22, C.cyan);
  rect(slide, 34, 39, 16, 2, C.cyan);
  text(slide, kicker, 60, 32, 520, 20, 10, C.navy, { bold: true });
  text(slide, title, 64, 70, 1140, 52, 29, C.navy, { bold: true, display: true, valign: "top", name: "Title" });
  text(slide, zhTitles[title] ?? "证据驱动的贷后监控与人工复核原型", 64, 124, 1140, 25, 13, C.blue, { bold: true, name: "Chinese subtitle" });
  rect(slide, 64, 652, 1152, 1, C.line);
  text(slide, "SYNTHETIC DEMO  |  MOCK AGENTS  |  HUMAN APPROVAL", 64, 665, 900, 18, 9, C.muted);
  text(slide, String(p.slides.items.length).padStart(2, "0"), 1170, 662, 45, 20, 10, C.muted, { align: "right" });
  return slide;
}

// 1. Cover: native, editable network motif rather than documentary imagery.
{
  const s = p.slides.add(); s.background.fill = C.white;
  rect(s, 0, 0, 10, 720, C.blue);
  rect(s, 64, 72, 9, 9, C.blue, { round: true }); rect(s, 67, 62, 3, 28, C.cyan); rect(s, 57, 75, 23, 3, C.cyan);
  text(s, "CREDITPULSE SENTINEL  |  POST-LENDING MONITORING", 92, 69, 720, 24, 11, C.navy, { bold: true });
  text(s, "CreditPulse\nSentinel", 74, 151, 650, 164, 46, C.navy, { bold: true, display: true, valign: "top", name: "Title" });
  text(s, "面向贷后监控的证据驱动预警与风险管理原型", 78, 330, 570, 32, 17, C.blue, { bold: true });
  text(s, "Evidence-led early warning with deterministic exposure analysis and human review", 78, 382, 560, 72, 18, C.muted, { valign: "top" });
  rect(s, 78, 558, 7, 46, C.blue);
  text(s, "Hong Kong AI Agent Challenge  |  Business & Finance", 102, 558, 580, 24, 13, C.navy, { bold: true });
  text(s, "Prototype proposal  |  31 December 2026", 102, 586, 500, 22, 11, C.muted);
  text(s, "All demonstration entities and data are synthetic.", 102, 612, 550, 20, 10, C.red, { bold: true });
  // Abstract dependency network, all editable vector shapes.
  rect(s, 820, 160, 310, 310, "#E8F1FF", { round: true });
  rect(s, 844, 182, 258, 258, "none", { round: true, stroke: C.cyan, strokeWidth: 2 });
  const nodes = [[860, 240, 64, C.cyan], [1030, 175, 48, C.blue], [1118, 300, 58, C.orange],
    [990, 390, 52, C.green], [825, 430, 40, "#8AB7EF"], [1150, 480, 38, "#A6C9F7"]];
  const edges = [[892,272,1054,199],[918,286,1118,300],[890,302,990,390],[854,303,845,430],[1024,206,1138,285],[1042,220,1010,390],[1040,397,1150,480],[880,430,965,410],[1090,315,1020,390]];
  for (const [x1,y1,x2,y2] of edges) {
    const dx=x2-x1, dy=y2-y1, len=Math.hypot(dx,dy), angle=Math.atan2(dy,dx)*180/Math.PI;
    const line=rect(s,x1,y1,len,2,"#43627A"); line.rotation=angle;
  }
  for (const [x,y,d,fill] of nodes) rect(s,x-d/2,y-d/2,d,d,fill,{round:true,stroke:C.navy,strokeWidth:3});
  text(s, "MARKET SIGNALS", 803, 520, 170, 18, 9, "#BBD1DE", { bold: true });
  text(s, "BORROWER BOOK", 997, 520, 160, 18, 9, "#BBD1DE", { bold: true });
  s.speakerNotes.text = ["Introduce CreditPulse Sentinel as a post-lending monitoring prototype.",
    "State clearly that the included companies, events, book and market series are synthetic and that mock agents are keyword heuristics."];
}

// 2. The workflow problem and product response.
{
  const s = base("Credit risk signals need a reviewable path to action");
  text(s, "A filing, market move or supplier disruption can matter only after it is linked to the borrower and its exposure.", 64, 151, 1080, 55, 19, C.muted, { valign: "top" });
  const cols = [
    ["01", "Signal arrives", "Filing, news, PR or forum text enters with a timestamp and source type."],
    ["02", "Evidence is checked", "Sanitisation, entity mapping, hard signals and citations keep the case traceable."],
    ["03", "Exposure is modelled", "A deterministic simulator estimates direct and graph-linked exposure under explicit assumptions."],
    ["04", "A person decides", "Policy sets severity. The assigned reviewer approves, edits or rejects proposed actions."],
  ];
  cols.forEach((d,i)=>{
    const x=64+i*290;
    rect(s,x,238,258,280,C.pale,{round:true,radius:"rounded-xl"});
    text(s,d[0],x+22,258,54,34,20,C.blue,{bold:true});
    text(s,d[1],x+22,310,215,34,19,C.navy,{bold:true});
    text(s,d[2],x+22,359,215,116,15,C.muted,{valign:"top"});
    if(i<3) rect(s,x+264,374,20,3,C.cyan);
  });
  text(s, "Designed for post-lending monitoring and analyst review, not autonomous lending decisions.", 64, 556, 1100, 34, 16, C.navy, { bold: true });
  s.speakerNotes.text = ["Frame the business workflow without claiming production performance.", "All inputs in this proposal's demo are synthetic."];
}

// 3. Architecture.
{
  const s = base("The pipeline separates language tasks from risk decisions");
  const stages = [
    ["1", "Shield", "Sanitise and\ndelimit external text", C.blue],
    ["2", "Gate", "Use materiality and\nhard-signal rules", C.blue],
    ["3", "Map + verify", "Link entity, source,\nclaims and signals", C.navy2],
    ["4", "Simulate", "Calculate EaR, graph\ncontagion and covenants", C.navy2],
    ["5", "Policy", "Set L0–L3 with\ndeterministic rules", C.orange],
    ["6", "Human", "Review proposed\nactions before closure", C.green],
  ];
  stages.forEach((d,i)=>{
    const x=46+i*199;
    rect(s,x,220,174,260,C.pale,{round:true,radius:"rounded-xl"});
    rect(s,x+18,240,42,42,d[3],{round:true});
    text(s,d[0],x+18,241,42,40,16,C.white,{bold:true,align:"center"});
    text(s,d[1],x+18,305,140,30,18,C.navy,{bold:true});
    text(s,d[2],x+18,352,140,78,14,C.muted,{valign:"top"});
    if(i<5) rect(s,x+178,350,18,3,C.cyan);
  });
  rect(s,64,526,1152,68,C.navy,{round:true,radius:"rounded-xl"});
  text(s,"LLM boundary",88,540,156,32,14,C.cyan,{bold:true});
  text(s,"LLMs may map and judge text. They cannot set alert severity or bypass the tool allow-list.",250,540,920,36,16,C.white);
  s.speakerNotes.text = ["The current mock agent is not a language model. The architecture supports live, record, replay and mock client modes.",
    "Severity is owned by the deterministic policy module. Tool use passes through the Guard allow-list."];
}

// 4. Synthetic demo cases.
{
  const s = base("Three synthetic cases exercise different failure modes");
  const rows = [
    ["E07  Silent distress", "Upbeat company message", "Compare text with planted price, volume and borrower signals"],
    ["E12  False alarm", "Unverified forum rumour", "Keep unsupported social claims at weak evidence"],
    ["E17  Supplier contagion", "Supplier winding-up filing", "Trace dependency edges into borrower exposure"],
  ];
  text(s,"DEMO CASE",64,176,250,24,11,C.blue,{bold:true});
  text(s,"INPUT",350,176,280,24,11,C.blue,{bold:true});
  text(s,"WHAT THE WORKFLOW SHOWS",680,176,500,24,11,C.blue,{bold:true});
  rows.forEach((r,i)=>{
    const y=220+i*116;
    rect(s,64,y,1152,90,i%2?C.white:C.pale,{stroke:C.line});
    text(s,r[0],84,y+20,250,50,17,C.navy,{bold:true});
    text(s,r[1],350,y+20,280,50,16,C.ink);
    text(s,r[2],680,y+16,500,58,15,C.muted,{valign:"top"});
  });
  text(s,"All case names, event texts, labels, prices and book figures are fictional.",64,586,1100,28,15,C.red,{bold:true});
  s.speakerNotes.text = ["Walk through E07, then E12, then E17 in the Guided demo tab.",
    "Do not present these designed scenarios as independently validated real-world results."];
}

// 5. Safety and accountability.
{
  const s = base("Safety controls keep recommendations reviewable");
  const left = [
    ["External text is untrusted", "Sanitiser flags and quarantines known injection patterns, then wraps source text as data."],
    ["Citations are checked", "Claims must quote the event with the matching source ID and timestamp."],
    ["Numbers come from tools", "Narrative values are checked against simulator outputs and source values."],
  ];
  const right = [
    ["Severity is deterministic", "Policy rules set L0–L3 and record disagreement with any model suggestion."],
    ["Tool access is restricted", "Agents receive only registered, recommend-only tools; failures and blocked calls are audited."],
    ["Review is explicit", "Pushed cases pause for a human decision. The pipeline has no default auto-approval."],
  ];
  for (const [items,x] of [[left,64],[right,660]]) {
    items.forEach((d,i)=>{
      const y=166+i*145;
      rect(s,x,y,556,118,C.pale,{round:true,radius:"rounded-xl"});
      rect(s,x,y,8,118,i===0?C.cyan:C.blue);
      text(s,d[0],x+24,y+17,510,30,17,C.navy,{bold:true});
      text(s,d[1],x+24,y+54,510,50,14,C.muted,{valign:"top"});
    });
  }
  text(s,"Audit records are hash-chained. Anchor the exported head hash outside the application to detect truncation.",64,616,1120,24,12,C.muted);
  s.speakerNotes.text = ["Describe these as implemented prototype controls, not a certification or guarantee of security.",
    "The audit chain detects in-file edits and reordering. Truncation detection requires an externally anchored head hash."];
}

// 6. Evidence boundary.
{
  const s = base("The prototype is testable, but its benchmark is synthetic");
  const nums = [["25","designer-labelled\nevents"],["10","hypothetical\nborrowers"],["26","graph nodes"],["0","real portfolio\nrecords"]];
  nums.forEach((d,i)=>{
    const x=64+i*288;
    rect(s,x,185,254,136,C.paleBlue,{round:true,radius:"rounded-xl"});
    text(s,d[0],x+22,203,210,48,30,C.blue,{bold:true});
    text(s,d[1],x+22,261,210,44,14,C.muted,{valign:"top"});
  });
  bullet(s,"Mock-mode agent outputs are designer-written keyword heuristics.",82,374,1090);
  bullet(s,"Existing event labels and red-team examples are self-authored; some have informed revisions.",82,428,1090);
  bullet(s,"No claim of real-world detection accuracy or live-LLM performance is made.",82,482,1090);
  bullet(s,"Real portfolio simulation needs authorised loan, collateral and covenant data.",82,536,1090);
  s.speakerNotes.text = ["The checked-in data has 25 synthetic events, 10 hypothetical borrowers and 26 graph nodes.",
    "The audit and tests show plumbing behaviour, not predictive quality. A real validation requires a separately sourced and labelled dataset."];
}

// 7. Pilot plan and value.
{
  const s = base("Pilot first: validate the workflow before production");
  const steps = [
    ["01", "Source", "Use licensed, timestamped issuer filings and authorised, anonymised portfolio data."],
    ["02", "Label", "Analysts label materiality, source quality and earliest detectable date with a written rubric."],
    ["03", "Evaluate", "Use time- and company-separated holdouts; report missed alerts, false alarms and review effort."],
    ["04", "Shadow", "Run beside the existing process. Compare alerts and time-to-review; no automated lending action."],
  ];
  steps.forEach((d,i)=>{
    const y=160+i*88;
    rect(s,64,y,52,52,i===3?C.green:C.blue,{round:true});
    text(s,d[0],64,y+1,52,50,15,C.white,{bold:true,align:"center"});
    text(s,d[1],142,y+1,150,29,18,C.navy,{bold:true});
    text(s,d[2],310,y+1,840,50,14,C.muted,{valign:"top"});
    if(i<3) rect(s,89,y+54,2,30,C.line);
  });
  rect(s,64,518,1152,1,C.line);
  text(s,"PROPOSED PILOT SUCCESS GATES  |  targets to validate with sponsor baseline",64,528,1120,18,10,C.blue,{bold:true});
  const gates=[["≥95%","source + timestamp traceability"],["≥20%","faster median triage vs baseline"],["100%","high alerts receive reviewer disposition"],["0","automated credit decisions"]];
  gates.forEach((d,i)=>{
    const x=64+i*292;
    rect(s,x,554,270,61,C.paleBlue,{round:true,radius:"rounded-xl"});
    text(s,d[0],x+14,560,90,32,23,C.blue,{bold:true});
    text(s,d[1],x+102,559,152,43,11,C.navy,{bold:true});
  });
  text(s,"Targets are proposed for a shadow pilot; none are measured results.",64,622,1120,18,10,C.muted);
  s.speakerNotes.text = ["The next validation step is a controlled shadow pilot, not autonomous decisioning.",
    "The numeric gates are proposed evaluation thresholds, not measured outcomes; set the baseline with the pilot sponsor.",
    "HKEXnews offers searchable listed-company announcements. Price data and document reuse must follow source terms.",
    "Source: https://www.hkexnews.hk/search/titlesearch.xhtml"];
}

// 8. Close with a concrete pilot decision.
{
  const s = base("Value and delivery: pilot first, scale only on evidence");
  rect(s,64,171,728,380,C.navy,{round:true,radius:"rounded-xl"});
  text(s,"PROPOSED BUYER",90,193,300,18,10,C.cyan,{bold:true});
  text(s,"Credit risk teams at banks, lenders and corporate finance groups",90,222,650,56,21,C.white,{bold:true,valign:"top"});
  rect(s,90,298,670,1,"#47617A");
  text(s,"Commercial path",90,318,210,24,14,C.cyan,{bold:true});
  text(s,"Paid shadow pilot → annual portfolio subscription + integration support",90,350,640,52,17,C.white,{bold:true,valign:"top"});
  text(s,"Social value",90,428,180,22,14,C.cyan,{bold:true});
  text(s,"Earlier, more consistent review; keep analysts in control and avoid automated credit decisions.",90,456,650,52,14,"#E2EBF4",{valign:"top"});
  rect(s,824,171,392,380,C.pale,{round:true,radius:"rounded-xl"});
  text(s,"Prototype delivery",850,194,330,30,18,C.navy,{bold:true});
  const roles=["Workflow and product design","Agent / tools / safety engineering","Synthetic evaluation and documentation"];
  roles.forEach((v,i)=>bullet(s,v,850,244+i*48,336,C.ink));
  rect(s,850,402,338,1,C.line);
  text(s,"Scale-up prerequisites",850,419,320,24,13,C.blue,{bold:true});
  text(s,"Authorised data, named reviewers, security review and measured pilot results.",850,451,320,68,13,C.muted,{valign:"top"});
  text(s,"Business model and savings are hypotheses; validate with pilot users before scale-up.",64,574,1120,20,11,C.muted);
  text(s,"CreditPulse Sentinel  |  Finance & Business  |  Human-in-the-loop prototype",64,604,1120,26,14,C.navy,{bold:true});
  s.speakerNotes.text = ["Close with a controlled evaluation and a clear business model hypothesis.",
    "The paid-pilot and subscription path is a proposal, not validated demand or revenue.",
    "Add the entrant's verified name and team roster to the submission email or the final entry materials."];
}

// 9. Verified participant details supplied with this revision request.
{
  const s = base("Team and competition details", "HONG KONG AI AGENT CHALLENGE");
  text(s, "Assigned Challenge entry", 64, 167, 1100, 34, 19, C.navy, { bold: true });
  const fields = [
    ["PARTICIPANT REFERENCE NUMBER", "AC-BF-1060"],
    ["TEAM NAME", "DTA"],
    ["COMPETITION TRACK", "Business & Finance", "Assigned Challenge"],
  ];
  fields.forEach((item, i) => {
    const x = 64 + i * 384;
    rect(s, x, 230, 356, 236, C.pale, { round: true, radius: "rounded-xl" });
    rect(s, x, 230, 356, 7, i === 2 ? C.cyan : C.blue, { round: true });
    text(s, item[0], x + 22, 263, 312, 26, 10, C.blue, { bold: true });
    if (item[2]) text(s, item[2], x + 22, 321, 312, 28, 15, C.muted, { bold: true });
    text(s, item[1], x + 22, item[2] ? 361 : 326, 312, 64, item[2] ? 22 : 28, C.navy, { bold: true });
  });
  text(s, "Participant details were copied from the team information supplied for this entry.", 64, 520, 1110, 28, 13, C.muted);
  s.speakerNotes.text = ["The supplied participant details list reference AC-BF-1060, team name DTA and the Assigned Challenge track Business & Finance."];
}

// 10. Close with a restrained thank-you slide in the same brand system.
{
  const s = p.slides.add();
  s.background.fill = C.navy;
  rect(s, 0, 0, 10, 720, C.blue);
  rect(s, 64, 68, 9, 9, C.cyan, { round: true });
  rect(s, 67, 58, 3, 28, C.blue);
  rect(s, 57, 71, 23, 3, C.blue);
  text(s, "CREDITPULSE SENTINEL", 94, 64, 520, 24, 11, "#D8E7F8", { bold: true });
  text(s, "Thank you", 64, 218, 860, 92, 52, C.white, { bold: true, display: true, valign: "top", name: "Title" });
  text(s, "感谢聆听", 68, 326, 520, 48, 25, C.cyan, { bold: true });
  rect(s, 68, 418, 520, 1, "#47617A");
  text(s, "Team DTA", 68, 449, 420, 30, 17, C.white, { bold: true });
  text(s, "Participant reference AC-BF-1060", 68, 487, 520, 26, 14, "#D8E7F8");
  text(s, "Business & Finance", 68, 521, 520, 26, 14, "#D8E7F8");
  text(s, "SYNTHETIC DATA, MOCK AGENTS, HUMAN REVIEW", 68, 635, 700, 20, 10, "#B7C9DE", { bold: true });
  const nodes = [[902,230,46,C.cyan],[1052,175,34,C.blue],[1140,300,44,C.orange],[1002,405,40,C.green],[846,430,32,"#8AB7EF"]];
  const edges = [[924,230,1036,180],[925,244,1118,297],[905,253,1002,385],[864,430,980,405],[1020,405,1128,315]];
  for (const [x1,y1,x2,y2] of edges) {
    const dx=x2-x1, dy=y2-y1, len=Math.hypot(dx,dy), angle=Math.atan2(dy,dx)*180/Math.PI;
    const line=rect(s,x1,y1,len,2,"#55718F"); line.rotation=angle;
  }
  for (const [x,y,d,fill] of nodes) rect(s,x-d/2,y-d/2,d,d,fill,{round:true,stroke:"#AFC7E3",strokeWidth:2});
  s.speakerNotes.text = ["Thank the judges and leave the team, participant reference and assigned track visible.",
    "Reiterate that the demo uses synthetic data and mock-mode keyword heuristics."];
}

// Render individual PNGs for visual review and export an editable PPTX.
for (const [i, slide] of p.slides.items.entries()) {
  const png = await p.export({ slide, format: "png", scale: 1 });
  await fs.writeFile(path.join(buildDir, `slide-${String(i + 1).padStart(2, "0")}.png`), new Uint8Array(await png.arrayBuffer()));
}
await (await PresentationFile.exportPptx(p)).save(draftPath);

// Add a restrained, native fade between slides. The supplied reference uses
// static pages, so this is a subtle presentation cue rather than a complex effect.
const { execFileSync } = await import("node:child_process");
execFileSync("C:/Users/nhan/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe", [
  path.join(outputDir, "add_fade_transitions.py"), draftPath, path.join(outputDir, "embedded_fonts"),
], { stdio: "inherit" });

const validation = await finalizePresentation({
  workspaceDir,
  candidatePath: draftPath,
  finalPath,
  pythonExecutable: "C:/Users/nhan/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe",
  integrityValidatorPath: path.join(skillDir, "container_tools/inspect_presentation_package_integrity.py"),
  layoutValidatorPath: path.join(skillDir, "container_tools/inspect_presentation_layout_geometry.py"),
  layoutArgs: ["--expected-slide-size-emu", "12192000,6858000", "--validate-bullet-geometry"],
  requestedContentSlideCount: 9,
  requiredNativeChartOwnerSlides: [],
  requiredNativeTableOwnerSlides: [],
  fontPolicy,
  verifyArtifactToolImport: true,
  receiptPath: path.join(buildDir, "validation-31Dec2026-teamdta-10slides.json"),
});
console.log(JSON.stringify(validation, null, 2));
