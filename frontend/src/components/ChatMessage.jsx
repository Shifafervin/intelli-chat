import { useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import api from "../services/api";

function CodeBlock({ children, className }) {
    const [copied, setCopied] = useState(false);

    const isBlock = className?.startsWith("language-");

    const handleCopy = async () => {
        const codeText = String(children).replace(/\n$/, "");

        try {
            await navigator.clipboard.writeText(codeText);
            setCopied(true);

            setTimeout(() => {
                setCopied(false);
            }, 2000);
        } catch (error) {
            console.error("Failed to copy code:", error);
        }
    };

    if (!isBlock) {
        return (
            <code className="rounded bg-slate-700 px-1.5 py-0.5 text-sm text-violet-300">
                {children}
            </code>
        );
    }

    const language = className.replace("language-", "");

    return (
        <div className="my-3 overflow-hidden rounded-xl border border-slate-700 bg-slate-950">
            <div className="flex items-center justify-between border-b border-slate-700 px-4 py-2">
                <span className="text-xs text-slate-400">
                    {language || "Code"}
                </span>

                <button
                    onClick={handleCopy}
                    className="text-xs font-medium text-violet-400 transition hover:text-violet-300"
                >
                    {copied ? "Copied!" : "Copy code"}
                </button>
            </div>

            <code className="block overflow-x-auto whitespace-pre p-4 text-sm leading-6 text-green-300">
                {children}
            </code>
        </div>
    );
}

function ChatMessage({ message }) {
    const isUser = message.role === "user";
    const [preview, setPreview] = useState(null);
    const [loadingPreview, setLoadingPreview] = useState(false);
    const [previewError, setPreviewError] = useState("");

    const openDocumentPreview = async (documentId) => {
        try {
            setLoadingPreview(true);
            setPreviewError("");
            setPreview(null);

            const response = await api.get(
                `/documents/${documentId}/preview`
            );

            setPreview(response.data);
        } catch (error) {
            console.error("Failed to load document preview:", error);
            setPreviewError("Unable to load document preview.");
        } finally {
            setLoadingPreview(false);
        }
    };

    return (
        <div className={`flex w-full ${isUser ? "justify-end" : "justify-start"}`}>
            <div
                className={`min-w-0 px-5 py-4 ${
                    isUser
                        ? "max-w-[85%] rounded-2xl bg-violet-600 text-white shadow-lg shadow-violet-950/20"
                        : "w-full max-w-4xl text-slate-200"
                }`}
            >
                {isUser ? (
                    <p className="whitespace-pre-wrap leading-7">
                        {message.content}
                    </p>
                ) : (
                   <div className="space-y-4 break-words text-[15px] leading-7">
                        <ReactMarkdown
                            remarkPlugins={[remarkGfm]}
                            components={{
                                h1: ({ children }) => (
                                    <h1 className="text-2xl font-bold text-white">
                                        {children}
                                    </h1>
                                ),

                                h2: ({ children }) => (
                                    <h2 className="text-xl font-bold text-white">
                                        {children}
                                    </h2>
                                ),

                                h3: ({ children }) => (
                                    <h3 className="text-lg font-semibold text-violet-300">
                                        {children}
                                    </h3>
                                ),

                                p: ({ children }) => (
                                    <p className="leading-7 text-slate-200">
                                        {children}
                                    </p>
                                ),

                                ul: ({ children }) => (
                                    <ul className="list-disc space-y-1 pl-6 text-slate-200">
                                        {children}
                                    </ul>
                                ),

                                ol: ({ children }) => (
                                    <ol className="list-decimal space-y-1 pl-6 text-slate-200">
                                        {children}
                                    </ol>
                                ),

                                li: ({ children }) => <li>{children}</li>,

                                strong: ({ children }) => (
                                    <strong className="font-bold text-white">
                                        {children}
                                    </strong>
                                ),

                                code: CodeBlock,

                                pre: ({ children }) => (
                                    <>{children}</>
                                ),

                                blockquote: ({ children }) => (
                                    <blockquote className="border-l-4 border-violet-500 pl-4 italic text-slate-400">
                                        {children}
                                    </blockquote>
                                ),

                                a: ({ children, href }) => (
                                    <a
                                        href={href}
                                        target="_blank"
                                        rel="noopener noreferrer"
                                        className="text-violet-400 underline hover:text-violet-300"
                                    >
                                        {children}
                                    </a>
                                ),

                                table: ({ children }) => (
                                    <div className="overflow-x-auto">
                                        <table className="w-full border-collapse text-left text-sm">
                                            {children}
                                        </table>
                                    </div>
                                ),

                                th: ({ children }) => (
                                    <th className="border border-slate-700 bg-slate-800 px-3 py-2 text-white">
                                        {children}
                                    </th>
                                ),

                                td: ({ children }) => (
                                    <td className="border border-slate-700 px-3 py-2 text-slate-300">
                                        {children}
                                    </td>
                                ),

                                hr: () => (
                                    <hr className="border-slate-700" />
                                ),
                            }}
                        >
                            {message.content || ""}
                        </ReactMarkdown>
                                        </div>
                )}

                {/* Sources */}
                {!isUser && message.sources?.length > 0 && (
                    <div className="mt-4 border-t border-slate-700 pt-3">
                        <h4 className="mb-2 text-sm font-semibold text-violet-300">
                            Sources
                        </h4>

                        <ul className="space-y-2">
                            {message.sources.map((source, index) => (
                                <li key={`${source.document_id || source.url}-${index}`}>
                                    {source.filename ? (
                                        <button
                                            onClick={() =>
                                                openDocumentPreview(source.document_id)
                                            }
                                            className="flex items-center gap-2 text-sm text-blue-400 hover:text-violet-300 hover:underline"
                                        >
                                            <span>📄</span>
                                            <span>
                                                {source.source_number ?? index + 1}. {source.filename}
                                            </span>
                                        </button>
                                    ) : (
                                        <a
                                            href={source.url}
                                            target="_blank"
                                            rel="noopener noreferrer"
                                            className="break-all text-sm text-blue-400 underline hover:text-blue-300"
                                        >
                                            {index + 1}. {source.title || source.url}
                                        </a>
                                    )}
                                </li>
                            ))}
                        </ul>
                    </div>
                )}
                {/* Document Preview */}
                {(loadingPreview || previewError || preview) && (
                    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4">
                        <div className="max-h-[85vh] w-full max-w-3xl overflow-hidden rounded-xl border border-slate-700 bg-slate-900 shadow-2xl">

                            <div className="flex items-center justify-between border-b border-slate-700 p-4">
                                <h3 className="font-semibold text-white">
                                    {preview?.filename || "Document Preview"}
                                </h3>

                                <button
                                    onClick={() => {
                                        setPreview(null);
                                        setPreviewError("");
                                    }}
                                    className="text-xl text-slate-400 hover:text-white"
                                >
                                    &times;
                                </button>
                            </div>

                            <div className="max-h-[70vh] overflow-y-auto p-5">
                                {loadingPreview && (
                                    <p className="text-slate-400">
                                        Loading document...
                                    </p>
                                )}

                                {previewError && (
                                    <p className="text-red-400">{previewError}</p>
                                )}

                                {preview && (
                                    <pre className="whitespace-pre-wrap break-words text-sm leading-7 text-slate-300">
                                        {preview.content}
                                    </pre>
                                )}
                            </div>
                        </div>
                    </div>
                )}
            </div>
        </div>
    );
}

export default ChatMessage;
