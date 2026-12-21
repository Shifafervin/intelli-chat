import { useEffect, useRef, useState } from "react";
import api from "../services/api";
import Navbar from "../components/Navbar";
import ChatMessage from "../components/ChatMessage";

function Chat() {
    const [conversations, setConversations] = useState([]);
    const [selectedConversation, setSelectedConversation] = useState(null);
    const [messages, setMessages] = useState([]);
    const [input, setInput] = useState("");
    const [sources, setSources] = useState([]);
    const [loading, setLoading] = useState(false);
    const [isInitializing, setIsInitializing] = useState(true);
    const [error, setError] = useState("");
    const [activeMenu, setActiveMenu] = useState(null);
    const [editingConversationId, setEditingConversationId] = useState(null);
    const [editingTitle, setEditingTitle] = useState("");
    const sidebarRef = useRef(null);
    const messagesEndRef = useRef(null);

    const token = localStorage.getItem("token");

    const authHeaders = {
        Authorization: `Bearer ${token}`,
    };

    // Load conversations
    const loadConversations = async () => {
        try {
            const response = await api.get("/conversations/", {
                headers: authHeaders,
            });

            setConversations(response.data);
        } catch (err) {
            console.error(err);
            setError("Unable to load conversations.");
        }
    };

    // Load conversations and restore the previously selected chat
    useEffect(() => {
        const loadInitialChat = async () => {
            try {
                const response = await api.get("/conversations/", {
                    headers: authHeaders,
                });

                const loadedConversations = response.data;

                setConversations(loadedConversations);

                const savedConversationId = localStorage.getItem(
                    "selectedConversationId"
                );

                if (savedConversationId) {
                    const previousConversation = loadedConversations.find(
                        (conversation) =>
                            String(conversation.id) === String(savedConversationId)
                    );

                    if (previousConversation) {
                        setSelectedConversation(previousConversation);

                        const messagesResponse = await api.get(
                            `/conversations/${previousConversation.id}/messages/`,
                            { headers: authHeaders }
                        );

                        setMessages(messagesResponse.data);
                    } else {
                        localStorage.removeItem("selectedConversationId");
                        setSelectedConversation(null);
                        setMessages([]);
                    }
                }
            } catch (err) {
                console.error("Failed to restore conversation:", err);
                setError("Unable to restore your previous conversation.");
            } finally {
                setIsInitializing(false);
            }
        };

        loadInitialChat();
    }, []);

    useEffect(() => {
        const handleOutsideClick = (event) => {
            if (
                sidebarRef.current &&
                !sidebarRef.current.contains(event.target)
            ) {
                setActiveMenu(null);
            }
        };

        const handleEscape = (event) => {
            if (event.key === "Escape") {
                setActiveMenu(null);
            }
        };

        document.addEventListener("mousedown", handleOutsideClick);
        document.addEventListener("keydown", handleEscape);

        return () => {
            document.removeEventListener("mousedown", handleOutsideClick);
            document.removeEventListener("keydown", handleEscape);
        };
    }, []);
    // Automatically scroll to the latest message
    useEffect(() => {
        messagesEndRef.current?.scrollIntoView({
            behavior: "smooth",
            block: "end",
        });
    }, [messages, selectedConversation]);


    // Start a new chat without creating a database record
    const createConversation = () => {
        if (loading) return;
        localStorage.removeItem("selectedConversationId");

        setSelectedConversation(null);
        setMessages([]);
        setInput("");
        setSources([]);
        setError("");
        setActiveMenu(null);
    };
        // Load messages
    const selectConversation = async (conversation) => {
        setSelectedConversation(conversation);
        localStorage.setItem("selectedConversationId", conversation.id);
        setMessages([]);
        setError("");

        try {
            const response = await api.get(
                `/conversations/${conversation.id}/messages/`,
                { headers: authHeaders }
            );

            setMessages(response.data);

        } catch (err) {
            console.error("Failed to load conversation:", err);
            setError("Unable to load conversation messages.");
        }
    };

    // Start renaming a conversation
    const startRename = (conversation) => {
        setEditingConversationId(conversation.id);
        setEditingTitle(conversation.title);
        setActiveMenu(null);
    };

    // Save the updated conversation title
    const saveConversationTitle = async (conversationId) => {
        const title = editingTitle.trim();

        if (!title) {
            setError("Conversation title cannot be empty.");
            return;
        }

        try {
            const response = await api.patch(
                `/conversations/${conversationId}`,
                { title },
                { headers: authHeaders }
            );

            setConversations((previous) =>
                previous.map((conversation) =>
                    conversation.id === conversationId
                        ? response.data
                        : conversation
                )
            );

            if (selectedConversation?.id === conversationId) {
                setSelectedConversation(response.data);
            }

            setEditingConversationId(null);
            setEditingTitle("");
            setError("");
        } catch (err) {
            console.error(err);
            setError("Unable to rename conversation.");
        }
    };

    // Delete a conversation
    const deleteConversation = async (conversationId) => {
        const confirmed = window.confirm(
            "Are you sure you want to delete this conversation?"
        );

        if (!confirmed) return;

        try {
            await api.delete(
                `/conversations/${conversationId}`,
                { headers: authHeaders }
            );

            setConversations((previous) =>
                previous.filter(
                    (conversation) => conversation.id !== conversationId
                )
            );

            if (selectedConversation?.id === conversationId) {
                setSelectedConversation(null);
                setMessages([]);
                localStorage.removeItem("selectedConversationId");
            }

            setActiveMenu(null);
            setError("");
        } catch (err) {
            console.error(err);
            setError("Unable to delete conversation.");
        }
    };

    // Send message using streaming API
    const sendMessage = async (e) => {
        e.preventDefault();

        if (!input.trim() || loading) {
            return;
        }

        const userText = input.trim();
        setInput("");
        setError("");
        setSources([]);

        setMessages((previous) => [
            ...previous,
            { role: "user", content: userText },
            { role: "assistant", content: "", sources: [] },
        ]);

        setLoading(true);

        try {
            // Create conversation only when the first message is sent
            let conversation = selectedConversation;

            if (!conversation) {
                const response = await api.post(
                    "/conversations/",
                    { title: "New Conversation" },
                    { headers: authHeaders }
                );

                conversation = response.data;

                setConversations((previous) => [
                    conversation,
                    ...previous,
                ]);

                setSelectedConversation(conversation);
                localStorage.setItem("selectedConversationId", conversation.id);
            }
            const response = await fetch(
                `http://127.0.0.1:8000/conversations/${conversation.id}/chat/stream`,
                {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json",
                        Authorization: `Bearer ${token}`,
                    },
                    body: JSON.stringify({ content: userText }),
                }
            );

            if (!response.ok) {
                let errorMessage = "Something went wrong. Please try again.";

                switch (response.status) {
                    case 401:
                        errorMessage = "Your session has expired. Please log in again.";
                        break;

                    case 403:
                        errorMessage = "You don't have permission to perform this action.";
                        break;

                    case 404:
                        errorMessage = "Conversation not found.";
                        break;

                    case 413:
                        errorMessage = "Your message exceeds the allowed context limit.";
                        break;

                    case 429:
                        errorMessage = "Too many requests. Please wait before trying again.";
                        break;

                    case 500:
                        errorMessage = "Internal server error. Please try again later.";
                        break;

                    case 503:
                        errorMessage = "AI service is temporarily unavailable. Please try again later.";
                        break;
                }

                throw new Error(errorMessage);
            }

            if (!response.body) {
                throw new Error("The server did not provide a response stream.");
            }

            const reader = response.body.getReader();
            const decoder = new TextDecoder();

            let buffer = "";

            while (true) {
                const { value, done } = await reader.read();

                if (done) break;

                buffer += decoder.decode(value, { stream: true });

                const events = buffer.split("\n\n");
                buffer = events.pop() || "";

                for (const event of events) {
                    const line = event
                        .split("\n")
                        .find((item) => item.startsWith("data: "));

                    if (!line) continue;

                    const data = JSON.parse(line.slice(6));
                    if (data.sources) {
                        setMessages((previous) => {
                            const updated = [...previous];
                            const lastIndex = updated.length - 1;

                            updated[lastIndex] = {
                                ...updated[lastIndex],
                                sources: data.sources,
                            };

                            return updated;
                        });
                    }
                    if (data.chunk) {
                        setMessages((previous) => {
                            const updated = [...previous];
                            const lastIndex = updated.length - 1;

                            updated[lastIndex] = {
                                ...updated[lastIndex],
                                content:
                                    updated[lastIndex].content + data.chunk,
                            };

                            return updated;
                        });
                    }

                    if (data.title) {
                        const conversationId = conversation.id;

                        setConversations((previous) =>
                            previous.map((conversation) =>
                                conversation.id === conversationId
                                    ? { ...conversation, title: data.title }
                                    : conversation
                            )
                        );

                        setSelectedConversation((previous) =>
                            previous?.id === conversationId
                                ? { ...previous, title: data.title }
                                : previous
                        );
                    }

                    if (data.error) {
                        throw new Error(data.error);
                    }
                }
            }

            await loadConversations();

        } catch (err) {
            console.error("Chat error:", err);

            setError(
                err.message || "Unable to get AI response. Please try again."
            );

        } finally {
            setLoading(false);
        }
    };

    return (
        <>
            <Navbar />

            <div className="flex h-[calc(100vh-64px)] overflow-hidden bg-slate-950">

                {/* Sidebar */}
                <aside
                    ref={sidebarRef}
                    className="flex w-72 shrink-0 flex-col border-r border-slate-800 bg-slate-950 p-5 text-white"
                >
                    <button
                        onClick={createConversation}
                        className="mb-6 flex w-full items-center justify-center gap-2 rounded-xl bg-violet-600 px-4 py-3 font-semibold text-white shadow-md shadow-violet-950/30 transition duration-200 hover:bg-violet-700 hover:shadow-lg active:scale-[0.98]"
                    >
                        + New Chat
                    </button>

                    <h2 className="mb-3 text-sm font-semibold text-slate-400">
                        CONVERSATIONS
                    </h2>

                    <div className="flex-1 space-y-2 overflow-y-auto pr-2 custom-scrollbar">
                        {conversations.map((conversation) => (
                            <div
                                key={conversation.id}
                                className={`relative flex items-center gap-2 rounded-xl px-3 py-3 transition duration-200 ${
                                    selectedConversation?.id === conversation.id
                                        ? "border border-violet-500/30 bg-violet-600/20 text-white shadow-sm"
                                        : "text-slate-300 hover:bg-slate-800 hover:text-white"
                                }`}
                            >
                                {editingConversationId === conversation.id ? (
                                    <div className="flex flex-1 gap-2">
                                        <input
                                            type="text"
                                            value={editingTitle}
                                            onChange={(e) => setEditingTitle(e.target.value)}
                                            onKeyDown={(e) => {
                                                if (e.key === "Enter") {
                                                    saveConversationTitle(conversation.id);
                                                }
                                                if (e.key === "Escape") {
                                                    setEditingConversationId(null);
                                                }
                                            }}
                                            autoFocus
                                            className="min-w-0 flex-1 rounded-lg border border-violet-500 bg-slate-950 px-2 py-1 text-sm text-white outline-none"
                                        />

                                        <button
                                            onClick={() => saveConversationTitle(conversation.id)}
                                            className="text-sm text-violet-400 transition hover:text-violet-300"
                                        >
                                            Save
                                        </button>
                                    </div>
                                ) : (
                                    <>
                                        <button
                                            onClick={() => selectConversation(conversation)}
                                            className="min-w-0 flex-1 truncate text-left text-sm"
                                        >
                                            {conversation.title}
                                        </button>

                                        <button
                                            onClick={() =>
                                                setActiveMenu(
                                                    activeMenu === conversation.id
                                                        ? null
                                                        : conversation.id
                                                )
                                            }
                                            className="rounded px-2 text-slate-300 transition hover:bg-slate-700 hover:text-white"
                                            aria-label={`Options for ${conversation.title}`}
                                        >
                                            ⋮
                                        </button>
                                    </>
                                )}

                                {activeMenu === conversation.id && (
                                    <div className="absolute right-2 top-10 z-30 w-40 rounded-xl border border-slate-700 bg-slate-900 p-1.5 shadow-2xl">
                                        <button
                                            onClick={() => startRename(conversation)}
                                            className="w-full rounded-lg px-3 py-2 text-left text-sm text-slate-200 transition hover:bg-slate-700 hover:text-white"
                                        >
                                            Rename
                                        </button>

                                        <button
                                            onClick={() => deleteConversation(conversation.id)}
                                            className="w-full rounded-lg px-3 py-2 text-left text-sm text-red-400 transition hover:bg-red-500/10 hover:text-red-300"
                                        >
                                            Delete
                                        </button>
                                    </div>
                                )}
                            </div>
                        ))}
                    </div>
                </aside>

                {/* Main Chat */}
                <main className="flex min-w-0 flex-1 flex-col overflow-hidden bg-slate-950">

                    <header className="border-b border-slate-800 bg-slate-900 px-8 py-5 shadow-sm">
                        <h2 className="text-lg font-semibold text-white">
                            {selectedConversation?.title || "IntelliChat AI"}
                        </h2>

                        <p className="mt-1 text-sm text-slate-400">
                            Powered by IntelliChat AI
                        </p>
                    </header>

                    {error && (
                        <p className="border-b border-red-500/20 bg-red-950/50 p-3 text-center text-red-400">
                            {error}
                        </p>
                    )}

                    <section className="flex-1 overflow-y-auto bg-slate-950 px-6 py-8 custom-scrollbar">
                        <div className="mx-auto flex w-full max-w-4xl flex-col gap-6">

                           {!isInitializing && !selectedConversation && (
                                <div className="flex min-h-[55vh] flex-col items-center justify-center text-center">

                                    {/* AI Icon */}
                                    <div className="mb-6 flex h-20 w-20 items-center justify-center rounded-3xl bg-violet-600/20 text-violet-400">
                                        <svg
                                            xmlns="http://www.w3.org/2000/svg"
                                            width="38"
                                            height="38"
                                            viewBox="0 0 24 24"
                                            fill="none"
                                            stroke="currentColor"
                                            strokeWidth="1.8"
                                            strokeLinecap="round"
                                            strokeLinejoin="round"
                                        >
                                            <path d="m12 3 1.9 5.8L20 11l-6.1 2.2L12 19l-2-5.8L4 11l6-2.2L12 3Z" />
                                            <path d="m19 14 1.2 2.8L23 18l-2.8 1.2L19 22l-1.2-2.8L15 18l2.8-1.2L19 14Z" />
                                        </svg>
                                    </div>

                                    {/* Welcome Heading */}
                                    <h1 className="mb-3 text-3xl font-bold tracking-tight text-white">
                                        What can I help you with?
                                    </h1>

                                    {/* Description */}
                                    <p className="max-w-md text-base text-slate-400">
                                        Ask IntelliChat anything. Let's figure it out together.
                                    </p>

                                </div>
                            )}
                                {messages.map((message, index) => (
                                <ChatMessage
                                    key={index}
                                    message={message}
                                />
                            ))}
                            <div ref={messagesEndRef} />
                        </div>
                    </section>

                    {/* Message Input */}
                    <div className="border-t border-slate-800 bg-slate-950 px-6 py-5">
                        <form
                            onSubmit={sendMessage}
                            className="mx-auto flex w-full max-w-4xl items-center gap-3 rounded-2xl border border-slate-700 bg-slate-900 px-4 py-3 shadow-lg transition focus-within:border-violet-500 focus-within:ring-2 focus-within:ring-violet-500/20"
                        >
                            <input
                                type="text"
                                value={input}
                                onChange={(e) => setInput(e.target.value)}
                                placeholder="Ask IntelliChat anything..."
                                disabled={loading}
                                className="min-h-10 flex-1 bg-transparent px-2 text-base text-white outline-none placeholder:text-slate-500 disabled:opacity-50"
                            />

                            <button
                                type="submit"
                                disabled={loading || !input.trim()}
                                aria-label="Send message"
                                className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-violet-600 text-white shadow-md transition hover:bg-violet-700 active:scale-95 disabled:cursor-not-allowed disabled:opacity-40"
                            >
                                {loading ? (
                                    <span className="text-xs">...</span>
                                ) : (
                                    <svg
                                        xmlns="http://www.w3.org/2000/svg"
                                        width="21"
                                        height="21"
                                        viewBox="0 0 24 24"
                                        fill="none"
                                        stroke="currentColor"
                                        strokeWidth="2"
                                        strokeLinecap="round"
                                        strokeLinejoin="round"
                                    >
                                        <path d="M12 19V5" />
                                        <path d="m5 12 7-7 7 7" />
                                    </svg>
                                )}
                            </button>
                        </form>

                        <p className="mt-3 text-center text-xs text-slate-500">
                            IntelliChat can make mistakes. Verify important information.
                        </p>
                    </div>
                </main>
            </div>
        </>
    );
}

export default Chat;