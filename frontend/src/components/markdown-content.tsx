"use client";

import { useState } from "react";
import type { ReactNode } from "react";
import katex from "katex";

type MarkdownContentProps = {
  content: string;
  className?: string;
};

type TableBlock = {
  type: "table";
  headers: string[];
  rows: string[][];
};

type Block =
  | { type: "paragraph"; text: string }
  | { type: "heading"; level: 1 | 2 | 3; text: string }
  | { type: "unordered-list"; items: string[] }
  | { type: "ordered-list"; items: string[] }
  | { type: "blockquote"; text: string }
  | { type: "code"; code: string; language: string | null }
  | { type: "math"; formula: string; displayMode: boolean }
  | TableBlock;

export function MarkdownContent({ content, className }: MarkdownContentProps) {
  const blocks = parseMarkdown(content);

  return (
    <div className={["markdown-content", className].filter(Boolean).join(" ")}>
      {blocks.map((block, index) => {
        const key = `${block.type}-${index}`;
        if (block.type === "heading") {
          if (block.level === 1) {
            return <h1 key={key}>{renderInline(block.text, key)}</h1>;
          }
          if (block.level === 2) {
            return <h2 key={key}>{renderInline(block.text, key)}</h2>;
          }
          return <h3 key={key}>{renderInline(block.text, key)}</h3>;
        }

        if (block.type === "unordered-list") {
          return (
            <ul key={key}>
              {block.items.map((item, itemIndex) => (
                <li key={`${key}-${itemIndex}`}>{renderInline(item, `${key}-${itemIndex}`)}</li>
              ))}
            </ul>
          );
        }

        if (block.type === "ordered-list") {
          return (
            <ol key={key}>
              {block.items.map((item, itemIndex) => (
                <li key={`${key}-${itemIndex}`}>{renderInline(item, `${key}-${itemIndex}`)}</li>
              ))}
            </ol>
          );
        }

        if (block.type === "blockquote") {
          return <blockquote key={key}>{renderInline(block.text, key)}</blockquote>;
        }

        if (block.type === "code") {
          return <CodeBlock key={key} code={block.code} language={block.language} />;
        }

        if (block.type === "math") {
          return <MathBlock key={key} formula={block.formula} displayMode={block.displayMode} />;
        }

        if (block.type === "table") {
          return (
            <div className="markdown-table-wrapper" key={key}>
              <table className="markdown-table">
                <thead>
                  <tr>
                    {block.headers.map((header, headerIndex) => (
                      <th key={`${key}-header-${headerIndex}`}>{renderInline(header, `${key}-header-${headerIndex}`)}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {block.rows.map((row, rowIndex) => (
                    <tr key={`${key}-row-${rowIndex}`}>
                      {row.map((cell, cellIndex) => (
                        <td key={`${key}-row-${rowIndex}-cell-${cellIndex}`}>{renderInline(cell, `${key}-row-${rowIndex}-cell-${cellIndex}`)}</td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          );
        }

        return <p key={key}>{renderInline(block.text, key)}</p>;
      })}
    </div>
  );
}

function parseMarkdown(content: string): Block[] {
  const lines = content.replace(/\r\n/g, "\n").split("\n");
  const blocks: Block[] = [];
  let index = 0;

  while (index < lines.length) {
    const rawLine = lines[index];
    const line = normalizeLatexEscapes(rawLine);
    const trimmed = line.trim();

    if (!trimmed) {
      index += 1;
      continue;
    }

    const tableBlock = parseTable(lines, index);
    if (tableBlock) {
      blocks.push(tableBlock.block);
      index = tableBlock.nextIndex;
      continue;
    }

    if (trimmed.startsWith("```")) {
      const language = trimmed.slice(3).trim() || null;
      const codeLines: string[] = [];
      index += 1;
      while (index < lines.length && !lines[index].trim().startsWith("```")) {
        codeLines.push(lines[index]);
        index += 1;
      }
      if (index < lines.length) {
        index += 1;
      }
      blocks.push({ type: "code", code: codeLines.join("\n").trimEnd(), language });
      continue;
    }

    if (trimmed.startsWith("$$")) {
      const { formula, nextIndex } = collectMathBlock(lines, index, "$$", "$$");
      blocks.push({ type: "math", formula, displayMode: true });
      index = nextIndex;
      continue;
    }

    if (trimmed.startsWith("\\[")) {
      const { formula, nextIndex } = collectMathBlock(lines, index, "\\[", "\\]");
      blocks.push({ type: "math", formula, displayMode: true });
      index = nextIndex;
      continue;
    }

    const headingMatch = trimmed.match(/^(#{1,3})\s+(.*)$/);
    if (headingMatch) {
      blocks.push({
        type: "heading",
        level: headingMatch[1].length as 1 | 2 | 3,
        text: headingMatch[2].trim(),
      });
      index += 1;
      continue;
    }

    if (/^>\s+/.test(trimmed)) {
      const quoteLines: string[] = [];
      while (index < lines.length && /^>\s+/.test(normalizeLatexEscapes(lines[index]).trim())) {
        quoteLines.push(normalizeLatexEscapes(lines[index]).trim().replace(/^>\s+/, ""));
        index += 1;
      }
      blocks.push({ type: "blockquote", text: quoteLines.join(" ") });
      continue;
    }

    if (/^[-*+]\s+/.test(trimmed)) {
      const items: string[] = [];
      while (index < lines.length && /^[-*+]\s+/.test(normalizeLatexEscapes(lines[index]).trim())) {
        items.push(normalizeLatexEscapes(lines[index]).trim().replace(/^[-*+]\s+/, ""));
        index += 1;
      }
      blocks.push({ type: "unordered-list", items });
      continue;
    }

    if (/^\d+\.\s+/.test(trimmed)) {
      const items: string[] = [];
      while (index < lines.length && /^\d+\.\s+/.test(normalizeLatexEscapes(lines[index]).trim())) {
        items.push(normalizeLatexEscapes(lines[index]).trim().replace(/^\d+\.\s+/, ""));
        index += 1;
      }
      blocks.push({ type: "ordered-list", items });
      continue;
    }

    const paragraphLines: string[] = [];
    while (index < lines.length) {
      const candidate = normalizeLatexEscapes(lines[index]).trim();
      if (
        !candidate ||
        candidate.startsWith("```") ||
        candidate.startsWith("$$") ||
        candidate.startsWith("\\[") ||
        /^(#{1,3})\s+/.test(candidate) ||
        /^>\s+/.test(candidate) ||
        /^[-*+]\s+/.test(candidate) ||
        /^\d+\.\s+/.test(candidate) ||
        isTableStart(lines, index)
      ) {
        break;
      }
      paragraphLines.push(candidate);
      index += 1;
    }
    blocks.push({ type: "paragraph", text: paragraphLines.join(" ") });
  }

  return blocks;
}

function parseTable(lines: string[], startIndex: number): { block: TableBlock; nextIndex: number } | null {
  if (!isTableStart(lines, startIndex)) {
    return null;
  }

  const headers = splitTableRow(normalizeLatexEscapes(lines[startIndex]));
  const rows: string[][] = [];
  let index = startIndex + 2;

  while (index < lines.length) {
    const rawLine = normalizeLatexEscapes(lines[index]);
    const trimmed = rawLine.trim();
    if (!trimmed || !trimmed.includes("|")) {
      break;
    }

    const cells = splitTableRow(rawLine);
    if (cells.length < 2) {
      break;
    }

    rows.push(normalizeTableCells(cells, headers.length));
    index += 1;
  }

  return {
    block: {
      type: "table",
      headers: normalizeTableCells(headers, headers.length),
      rows,
    },
    nextIndex: index,
  };
}

function isTableStart(lines: string[], index: number): boolean {
  if (index + 1 >= lines.length) {
    return false;
  }
  const header = normalizeLatexEscapes(lines[index]).trim();
  const separator = normalizeLatexEscapes(lines[index + 1]).trim();
  if (!header.includes("|") || !separator.includes("|")) {
    return false;
  }
  const headerCells = splitTableRow(header);
  const separatorCells = splitTableRow(separator);
  if (headerCells.length < 2 || separatorCells.length !== headerCells.length) {
    return false;
  }
  return separatorCells.every((cell) => /^:?-{3,}:?$/.test(cell.replace(/\s+/g, "")));
}

function splitTableRow(line: string): string[] {
  const trimmed = line.trim().replace(/^\|/, "").replace(/\|$/, "");
  return trimmed.split("|").map((cell) => cell.trim());
}

function normalizeTableCells(cells: string[], width: number): string[] {
  const normalized = [...cells];
  while (normalized.length < width) {
    normalized.push("");
  }
  return normalized.slice(0, width);
}

function collectMathBlock(lines: string[], startIndex: number, startDelimiter: string, endDelimiter: string) {
  const normalizedStart = normalizeLatexEscapes(lines[startIndex]).trim();
  const sameLine = extractSameLineMath(normalizedStart, startDelimiter, endDelimiter);
  if (sameLine !== null) {
    return { formula: sameLine, nextIndex: startIndex + 1 };
  }

  const parts: string[] = [];
  let index = startIndex;
  let firstLine = true;
  while (index < lines.length) {
    let current = normalizeLatexEscapes(lines[index]);
    if (firstLine) {
      current = current.replace(startDelimiter, "").trim();
      firstLine = false;
    }
    const endPosition = current.indexOf(endDelimiter);
    if (endPosition >= 0) {
      parts.push(current.slice(0, endPosition));
      return { formula: parts.join("\n").trim(), nextIndex: index + 1 };
    }
    parts.push(current);
    index += 1;
  }

  return { formula: parts.join("\n").trim(), nextIndex: lines.length };
}

function extractSameLineMath(line: string, startDelimiter: string, endDelimiter: string): string | null {
  if (!line.startsWith(startDelimiter)) {
    return null;
  }
  const tail = line.slice(startDelimiter.length);
  const endIndex = tail.lastIndexOf(endDelimiter);
  if (endIndex < 0) {
    return null;
  }
  return tail.slice(0, endIndex).trim();
}

function renderInline(text: string, keyPrefix: string): ReactNode[] {
  const normalized = normalizeLatexEscapes(text);
  const pattern = /(\$\$[\s\S]+?\$\$|\$[^$\n]+\$|\\\[[\s\S]+?\\\]|\\\([^\n]+?\\\)|\*\*[^*]+\*\*|`[^`]+`|\[[^\]]+\]\([^)]+\))/g;
  const parts = normalized.split(pattern).filter(Boolean);

  return parts.map((part, index) => {
    const key = `${keyPrefix}-${index}`;
    if (part.startsWith("**") && part.endsWith("**")) {
      return <strong key={key}>{part.slice(2, -2)}</strong>;
    }
    if (part.startsWith("`") && part.endsWith("`")) {
      return <code key={key}>{part.slice(1, -1)}</code>;
    }
    const linkMatch = part.match(/^\[([^\]]+)\]\(([^)]+)\)$/);
    if (linkMatch) {
      return (
        <a key={key} href={linkMatch[2]} rel="noreferrer" target="_blank">
          {linkMatch[1]}
        </a>
      );
    }
    if (isMathToken(part)) {
      return <MathInline key={key} expression={stripMathDelimiters(part)} />;
    }
    return part;
  });
}

function isMathToken(part: string): boolean {
  return (
    (part.startsWith("$") && part.endsWith("$")) ||
    (part.startsWith("\\(") && part.endsWith("\\)")) ||
    (part.startsWith("\\[") && part.endsWith("\\]"))
  );
}

function stripMathDelimiters(value: string): string {
  if (value.startsWith("$$") && value.endsWith("$$")) {
    return value.slice(2, -2).trim();
  }
  if (value.startsWith("$") && value.endsWith("$")) {
    return value.slice(1, -1).trim();
  }
  if ((value.startsWith("\\(") && value.endsWith("\\)")) || (value.startsWith("\\[") && value.endsWith("\\]"))) {
    return value.slice(2, -2).trim();
  }
  return value.trim();
}

function normalizeLatexEscapes(value: string): string {
  return value.replace(/\\\\(?=[A-Za-z()[\]{}])/g, "\\");
}

function MathInline({ expression }: { expression: string }) {
  return <span className="markdown-math-inline" dangerouslySetInnerHTML={{ __html: renderMath(expression, false) }} />;
}

function MathBlock({ formula, displayMode }: { formula: string; displayMode: boolean }) {
  return <div className="markdown-math-block" dangerouslySetInnerHTML={{ __html: renderMath(formula, displayMode) }} />;
}

function CodeBlock({ code, language }: { code: string; language: string | null }) {
  const [copied, setCopied] = useState(false);

  async function handleCopy() {
    if (!code) {
      return;
    }
    try {
      await navigator.clipboard.writeText(code);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1600);
    } catch {
      setCopied(false);
    }
  }

  return (
    <div className="markdown-code-block">
      <div className="markdown-code-block__toolbar">
        <span>{language ?? "代码"}</span>
        <button className="markdown-code-block__copy" onClick={handleCopy} type="button">
          {copied ? "已复制" : "复制"}
        </button>
      </div>
      <pre>
        <code>{code}</code>
      </pre>
    </div>
  );
}

function renderMath(expression: string, displayMode: boolean): string {
  return katex.renderToString(expression, {
    displayMode,
    throwOnError: false,
    strict: "ignore",
    output: "html",
  });
}
