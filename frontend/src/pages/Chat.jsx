import { useEffect, useState } from "react";
import api from "../services/api";
import Navbar from "../components/Navbar";

function Chat() {
    const [conversations, setConversations] = useState([]);
    const [selectedConversation, setSelectedConversation] = useState(null);
    const [messages, setMessages] = useState([]);
    const [input, setInput] = useState("");
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState("");
    const [activeMenu, setActiveMenu] = useState(null);
    const [editingConversationId, setEditingConversationId] = useState(null);
    const [editingTitle, setEditingTitle] = useState("");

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

    useEffect(() => {
        const loadInitialChat = async () => {
            try {
                const response = await api.get("/conversations/", {
                    headers: authHeaders,
                });

                const conversationList = response.data;

                setConversations(conversationList);

                // Automatically open the latest conversation
                if (conversationList.length > 0) {
                    const latestConversation = conversationList[0];

                    setSelectedConversation(latestConversation);

                    const messagesResponse = await api.get(
                        `/conversations/${latestConversation.id}/messages/`,
                        { headers: authHeaders }
                    );

                    setMessages(messagesResponse.data);
                }

            } catch (err) {
                console.error("Failed to load initial chat:", err);
                setError("Unable to load conversations.");
            }
        };

        loadInitialChat();
    }, []);

    // const generateConversationTitle = (message) => {
    //     const words = message
    //         .replace(/\s+/g, " ")
    //         .trim()
    //         .split(" ");

    //     const title = words.slice(0, 5).join(" ");

    //     return words.length > 5 ? `${title}...` : title;
    // };

    // Create new conversation
    const createConversation = async () => {
        try {
            const response = await api.post(
                "/conversations/",
                { title: "New Conversation" },
                { headers: authHeaders }
            );

            setConversations((previous) => [
                response.data,
                ...previous,
            ]);

            setSelectedConversation(response.data);
            setMessages([]);
            setError("");
        } catch (err) {
            console.error(err);
            setError("Unable to create conversation.");
        }
    };

    // Load messages
    const selectConversation = async (conversation) => {
        setSelectedConversation(conversation);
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

        if (!input.trim() || !selectedConversation || loading) {
            return;
        }

        const userText = input.trim();
        setInput("");
        setError("");

        // const isFirstMessage = messages.length === 0;

        // if (isFirstMessage) {
        //     const newTitle = generateConversationTitle(userText);

        //     try {
        //         const titleResponse = await api.patch(
        //             `/conversations/${selectedConversation.id}`,
        //             { title: newTitle },
        //             { headers: authHeaders }
        //         );

        //         setSelectedConversation(titleResponse.data);

        //         setConversations((previous) =>
        //             previous.map((conversation) =>
        //                 conversation.id === selectedConversation.id
        //                     ? titleResponse.data
        //                     : conversation
        //             )
        //         );
        //     } catch (err) {
        //         console.error("Failed to update conversation title:", err);
        //     }
        // }

        setMessages((previous) => [
            ...previous,
            { role: "user", content: userText },
            { role: "assistant", content: "" },
        ]);

        setLoading(true);

        try {
            const response = await fetch(
                `http://127.0.0.1:8000/conversations/${selectedConversation.id}/chat/stream`,
                {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json",
                        Authorization: `Bearer ${token}`,
                    },
                    body: JSON.stringify({ content: userText }),
                }
            );

            if (!response.ok || !response.body) {
                throw new Error("Chat request failed.");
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
                        const conversationId = selectedConversation.id;

                        // Update the conversation title in the sidebar
                        setConversations((previous) =>
                            previous.map((conversation) =>
                                conversation.id === conversationId
                                    ? { ...conversation, title: data.title }
                                    : conversation
                            )
                        );

                        // Update the selected conversation title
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
            console.error(err);
            setError("Unable to get AI response. Please try again.");
        } finally {
            setLoading(false);
        }
    };

    return (
        <>
            <Navbar />

            <div className="flex h-screen">
            {/* Sidebar */}
            <aside className="w-72 bg-slate-900 p-5 text-white flex flex-col">

                <button
                    onClick={createConversation}
                    className="mb-6 w-full rounded-xl bg-blue-600 px-4 py-3 font-medium text-white transition hover:bg-blue-700"
                >
                    + New Chat
                </button>

                <h2 className="mb-3 text-sm font-semibold text-slate-400">
                    CONVERSATIONS
                </h2>

                <div className="space-y-2">
                    {conversations.map((conversation) => (
                        <div
                            key={conversation.id}
                            className="relative flex items-center gap-2 rounded-lg px-2 py-2 transition hover:bg-slate-700"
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
                                        className="min-w-0 flex-1 rounded border border-slate-500 bg-slate-800 px-2 py-1 text-sm text-white outline-none"
                                    />

                                    <button
                                        onClick={() => saveConversationTitle(conversation.id)}
                                        className="text-sm text-green-400 hover:text-green-300"
                                    >
                                        Save
                                    </button>
                                </div>
                            ) : (
                                <>
                                    <button
                                        onClick={() => selectConversation(conversation)}
                                        className={`min-w-0 flex-1 truncate text-left text-sm ${
                                            selectedConversation?.id === conversation.id
                                                ? "text-white"
                                                : "text-slate-300"
                                        }`}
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
                                        className="rounded px-2 text-slate-300 hover:bg-slate-600"
                                        aria-label={`Options for ${conversation.title}`}
                                    >
                                        ⋮
                                    </button>
                                </>
                            )}

                            {activeMenu === conversation.id && (
                                <div className="absolute right-2 top-10 z-20 w-36 rounded-lg border border-slate-600 bg-slate-800 p-1 shadow-xl">
                                    <button
                                        onClick={() => startRename(conversation)}
                                        className="w-full rounded px-3 py-2 text-left text-sm text-white hover:bg-slate-700"
                                    >
                                        Rename
                                    </button>

                                    <button
                                        onClick={() => deleteConversation(conversation.id)}
                                        className="w-full rounded px-3 py-2 text-left text-sm text-red-400 hover:bg-slate-700"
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
            <main className="flex flex-1 flex-col">

                <header className="border-b bg-white p-4">
                    <h2 className="text-xl font-semibold text-slate-800">
                        {selectedConversation?.title || "Start a conversation"}
                    </h2>
                </header>

                {error && (
                    <p className="bg-red-100 p-3 text-center text-red-700">
                        {error}
                    </p>
                )}

                <section className="flex-1 space-y-4 overflow-y-auto p-6">

                    {!selectedConversation && (
                        <div className="flex h-full items-center justify-center text-slate-500">
                            Create a new chat to get started.
                        </div>
                    )}

                    {messages.map((message, index) => (
                        <div
                            key={index}
                            className={`flex ${
                                message.role === "user"
                                    ? "justify-end"
                                    : "justify-start"
                            }`}
                        >
                            <div
                                className={`max-w-2xl whitespace-pre-wrap rounded-xl px-4 py-3 ${
                                    message.role === "user"
                                        ? "bg-blue-600 text-white"
                                        : "bg-white text-slate-800 shadow"
                                }`}
                            >
                                {message.content}
                            </div>
                        </div>
                    ))}

                </section>

                {/* Message Input */}
                <form
                    onSubmit={sendMessage}
                    className="flex gap-3 border-t bg-white p-4"
                >
                    <input
                        type="text"
                        value={input}
                        onChange={(e) => setInput(e.target.value)}
                        placeholder="Ask IntelliChat anything..."
                        disabled={!selectedConversation || loading}
                        className="flex-1 rounded-lg border border-slate-300 px-4 py-3 outline-none focus:border-blue-500"
                    />

                    <button
                        type="submit"
                        disabled={!selectedConversation || loading || !input.trim()}
                        className="rounded-lg bg-blue-600 px-6 py-3 font-semibold text-white hover:bg-blue-700 disabled:opacity-50"
                    >
                        {loading ? "Thinking..." : "Send"}
                    </button>
                </form>

            </main>
               </div>
    </>
    );
}

export default Chat;