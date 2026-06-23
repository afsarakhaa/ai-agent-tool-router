// Renders assistant responses as Markdown (the LLM tool often returns bold,
// lists, links, etc.). react-markdown does not render raw HTML by default, so
// this is XSS-safe. Element styles are tuned to sit nicely inside a chat bubble.
import ReactMarkdown, { type Components } from "react-markdown";
import rehypeKatex from "rehype-katex";
import remarkMath from "remark-math";
import "katex/dist/katex.min.css"; // rehype-katex does not import the CSS itself

const COMPONENTS: Components = {
  p: ({ children }) => <p className="mb-2 break-words last:mb-0">{children}</p>,
  ul: ({ children }) => (
    <ul className="mb-2 list-disc space-y-1 pl-5 last:mb-0">{children}</ul>
  ),
  ol: ({ children }) => (
    <ol className="mb-2 list-decimal space-y-1 pl-5 last:mb-0">{children}</ol>
  ),
  li: ({ children }) => <li className="marker:text-slate-400">{children}</li>,
  strong: ({ children }) => <strong className="font-semibold">{children}</strong>,
  em: ({ children }) => <em className="italic">{children}</em>,
  a: ({ children, href }) => (
    <a
      href={href}
      target="_blank"
      rel="noreferrer noopener"
      className="font-medium text-blue-600 underline underline-offset-2 hover:text-blue-700"
    >
      {children}
    </a>
  ),
  code: ({ children }) => (
    <code className="rounded bg-slate-100 px-1 py-0.5 font-mono text-[0.85em] text-slate-800">
      {children}
    </code>
  ),
  pre: ({ children }) => (
    <pre className="mb-2 overflow-x-auto rounded-lg bg-slate-900 p-3 text-xs leading-relaxed text-slate-100 last:mb-0">
      {children}
    </pre>
  ),
  h1: ({ children }) => <h4 className="mb-1 font-semibold last:mb-0">{children}</h4>,
  h2: ({ children }) => <h4 className="mb-1 font-semibold last:mb-0">{children}</h4>,
  h3: ({ children }) => <h4 className="mb-1 font-semibold last:mb-0">{children}</h4>,
  blockquote: ({ children }) => (
    <blockquote className="my-2 border-l-2 border-slate-300 pl-3 text-slate-500">
      {children}
    </blockquote>
  ),
};

export default function Markdown({ content }: { content: string }) {
  return (
    <div className="md-body">
      <ReactMarkdown
        components={COMPONENTS}
        remarkPlugins={[remarkMath]}
        rehypePlugins={[rehypeKatex]}
      >
        {content}
      </ReactMarkdown>
    </div>
  );
}
