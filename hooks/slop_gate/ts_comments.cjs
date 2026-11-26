// Usage: node ts_comments.cjs <repo> [<fallback node_modules>] < source ; prints [{line, text}] per comment line.
// Uses the repo's own typescript package, else the fallback (global npm root); exits 3 when neither has one.
let ts;
try {
  ts = require(require.resolve("typescript", { paths: [process.argv[2] || process.cwd(), process.argv[3]].filter(Boolean) }));
} catch (e) {
  process.exit(3);
}
const src = require("fs").readFileSync(0, "utf8");
const scanner = ts.createScanner(ts.ScriptTarget.Latest, false, ts.LanguageVariant.JSX, src);
const lineStarts = ts.computeLineStarts(src);
const out = [];
for (let k = scanner.scan(); k !== ts.SyntaxKind.EndOfFileToken; k = scanner.scan()) {
  if (k === ts.SyntaxKind.SingleLineCommentTrivia || k === ts.SyntaxKind.MultiLineCommentTrivia) {
    const start = scanner.getTokenPos ? scanner.getTokenPos() : scanner.getTokenStart();
    const text = scanner.getTokenText();
    const first = ts.computeLineAndCharacterOfPosition(lineStarts, start).line + 1;
    text.split("\n").forEach((t, i) => out.push({ line: first + i, text: t }));
  }
}
process.stdout.write(JSON.stringify(out));
