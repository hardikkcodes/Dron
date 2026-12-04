import { Fragment, useMemo } from "react";
import guide from "../../../docs/USER_GUIDE.md?raw";

/** Inline markdown: **bold**, *italic*, `code`, [text](link). */
function inline(text: string, key: string): JSX.Element {
  const parts: JSX.Element[] = [];
  const re = /(\*\*[^*]+\*\*|\*[^*\s][^*]*\*|`[^`]+`|\[[^\]]+\]\([^)]+\))/g;
  let last = 0;
  let m: RegExpExecArray | null;
  let i = 0;
  while ((m = re.exec(text))) {
    if (m.index > last) parts.push(<Fragment key={`${key}t${i++}`}>{text.slice(last, m.index)}</Fragment>);
    const tok = m[0];
    if (tok.startsWith("**")) parts.push(<b key={`${key}b${i++}`}>{tok.slice(2, -2)}</b>);
    else if (tok.startsWith("`")) parts.push(<code key={`${key}c${i++}`}>{tok.slice(1, -1)}</code>);
    else if (tok.startsWith("[")) parts.push(<b key={`${key}l${i++}`}>{tok.slice(1, tok.indexOf("]"))}</b>);
    else parts.push(<i key={`${key}i${i++}`}>{tok.slice(1, -1)}</i>);
    last = m.index + tok.length;
  }
  if (last < text.length) parts.push(<Fragment key={`${key}e`}>{text.slice(last)}</Fragment>);
  return <>{parts}</>;
}

const slug = (s: string) => s.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");

/** A small markdown renderer for the user guide (headings, lists, tables, paragraphs). */
function render(md: string): JSX.Element[] {
  const lines = md.replace(/\r/g, "").split("\n");
  const out: JSX.Element[] = [];
  let i = 0;
  let k = 0;
  while (i < lines.length) {
    const line = lines[i];
    if (!line.trim()) { i++; continue; }
    if (line.startsWith("# ")) { out.push(<h1 key={k++}>{line.slice(2)}</h1>); i++; continue; }
    if (line.startsWith("## ")) { const t = line.slice(3); out.push(<h2 key={k++} id={slug(t)}>{t}</h2>); i++; continue; }
    if (line.startsWith("### ")) { out.push(<h3 key={k++}>{line.slice(4)}</h3>); i++; continue; }
    if (line.startsWith("---")) { out.push(<hr key={k++} />); i++; continue; }
    if (line.startsWith("|")) {
      const rows: string[][] = [];
      while (i < lines.length && lines[i].startsWith("|")) {
        const cells = lines[i].trim().replace(/^\||\|$/g, "").split("|").map((c) => c.trim());
        if (!cells.every((c) => /^:?-+:?$/.test(c))) rows.push(cells);
        i++;
      }
      const [head, ...body] = rows;
      out.push(
        <table key={k++} className="datatable guide-table">
          <thead><tr>{head.map((c, j) => <th key={j}>{inline(c, `h${k}${j}`)}</th>)}</tr></thead>
          <tbody>{body.map((r, ri) => <tr key={ri}>{r.map((c, j) => <td key={j}>{inline(c, `c${k}${ri}${j}`)}</td>)}</tr>)}</tbody>
        </table>,
      );
      continue;
    }
    if (/^(\s*)- /.test(line) || /^\d+\. /.test(line)) {
      const ordered = /^\d+\. /.test(line);
      const items: string[] = [];
      while (i < lines.length && (ordered ? /^\d+\. /.test(lines[i]) : /^- /.test(lines[i]) || /^ {2,}\S/.test(lines[i]))) {
        if (/^ {2,}\S/.test(lines[i]) && items.length) items[items.length - 1] += " " + lines[i].trim();
        else items.push(lines[i].replace(/^(\d+\.|-) /, ""));
        i++;
      }
      const Tag = ordered ? "ol" : "ul";
      out.push(<Tag key={k++} className="guide-list">{items.map((t, j) => <li key={j}>{inline(t, `l${k}${j}`)}</li>)}</Tag>);
      continue;
    }
    const para: string[] = [];
    while (i < lines.length && lines[i].trim() && !/^(#|\||- |\d+\. |---)/.test(lines[i])) para.push(lines[i++].trim());
    out.push(<p key={k++}>{inline(para.join(" "), `p${k}`)}</p>);
  }
  return out;
}

/** The user guide, inside Dron. */
export default function Guide() {
  const body = useMemo(() => render(guide), []);
  const toc = useMemo(() => guide.split("\n").filter((l) => l.startsWith("## ")).map((l) => l.slice(3).trim()), []);
  return (
    <div className="guide-layout">
      <nav className="card titled guide-toc">
        <div className="box-title"><span>Contents</span></div>
        <ol>
          {toc.map((t) => (
            <li key={t}><button className="link small" onClick={() => document.getElementById(slug(t))?.scrollIntoView({ behavior: "smooth" })}>{t.replace(/^\d+\.\s*/, "")}</button></li>
          ))}
        </ol>
      </nav>
      <article className="card guide">{body}</article>
    </div>
  );
}
