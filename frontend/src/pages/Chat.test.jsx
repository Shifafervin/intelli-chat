import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, waitFor, act, fireEvent } from "@testing-library/react";
import { Provider } from "react-redux";
import { MemoryRouter } from "react-router-dom";
import { configureStore } from "@reduxjs/toolkit";

import Chat from "./Chat";
import authReducer from "../features/auth/authSlice";
import api from "../services/api";

// Mock API requests
vi.mock("../services/api", () => ({
    default: {
        get: vi.fn(),
        post: vi.fn(),
    },
}));

describe("Chat Page", () => {

    let store;

    beforeEach(() => {
        localStorage.setItem("token", "test-token");

        store = configureStore({
            reducer: {
                auth: authReducer,
            },
            preloadedState: {
                auth: {
                    user: {
                        username: "test_user",
                        email: "test@example.com",
                    },
                    token: "test-token",
                    isAuthenticated: true,
                    loading: false,
                    error: null,
                },
            },
        });

        api.get.mockResolvedValue({
            data: [],
        });
    });

    const renderChat = () => {
        return render(
            <Provider store={store}>
                <MemoryRouter>
                    <Chat />
                </MemoryRouter>
            </Provider>
        );
    };

    it("should display the chat page", async () => {
        renderChat();

        expect(
            screen.getByText("Start a conversation")
        ).toBeInTheDocument();

        await waitFor(() => {
            expect(api.get).toHaveBeenCalled();
        });
    });

    it("should display the message input", async () => {
        renderChat();

        await act(async () => {
            await new Promise(resolve => setTimeout(resolve, 0));
        });

        expect(
            screen.getByPlaceholderText("Ask IntelliChat anything...")
        ).toBeInTheDocument();
    });

    it("should disable Send button when no conversation is selected", async () => {
        renderChat();

        await act(async () => {
            await new Promise(resolve => setTimeout(resolve, 0));
        });

        expect(
            screen.getByRole("button", { name: "Send" })
        ).toBeDisabled();
    });
    it("should create a new conversation", async () => {
            api.post.mockResolvedValue({
                data: {
                    id: "123",
                    title: "New Conversation",
                },
            });

            renderChat();

            await act(async () => {
                await new Promise(resolve => setTimeout(resolve, 0));
            });

            fireEvent.click(
                screen.getByRole("button", { name: /New Chat/i })
            );

            await waitFor(() => {
                expect(api.post).toHaveBeenCalledWith(
                    "/conversations/",
                    { title: "New Conversation" },
                    expect.any(Object)
                );
            });

            expect(
                screen.getAllByText("New Conversation")
            ).toHaveLength(2);
        });
        it("should send a message and display the AI streaming response", async () => {

            // Mock the streaming API response
            const mockStream = new ReadableStream({
                start(controller) {
                    const encoder = new TextEncoder();

                    controller.enqueue(
                        encoder.encode(
                            'data: {"chunk":"Hello "}\n\n' +
                            'data: {"chunk":"from AI!"}\n\n'
                        )
                    );

                    controller.close();
                },
            });

            vi.stubGlobal(
                "fetch",
                vi.fn().mockResolvedValue({
                    ok: true,
                    body: mockStream,
                })
            );

            // Mock conversation creation
            api.post.mockResolvedValue({
                data: {
                    id: "123",
                    title: "New Conversation",
                },
            });

            renderChat();

            // Wait for initial loading
            await act(async () => {
                await new Promise(resolve => setTimeout(resolve, 0));
            });

            // Create a conversation
            fireEvent.click(
                screen.getByRole("button", { name: /New Chat/i })
            );

            await screen.findAllByText("New Conversation");
            // Enter a message
            const input = screen.getByPlaceholderText(
                "Ask IntelliChat anything..."
            );

            fireEvent.change(input, {
                target: { value: "Hi AI" },
            });

            // Click Send
            fireEvent.click(
                screen.getByRole("button", { name: "Send" })
            );

            // Verify user message and AI response
            expect(await screen.findByText("Hi AI")).toBeInTheDocument();

            expect(
                await screen.findByText("Hello from AI!")
            ).toBeInTheDocument();

            // Verify streaming endpoint was called
            expect(fetch).toHaveBeenCalledWith(
                "http://127.0.0.1:8000/conversations/123/chat/stream",
                expect.objectContaining({
                    method: "POST",
                    body: JSON.stringify({ content: "Hi AI" }),
                })
            );

            vi.unstubAllGlobals();
        });
    });    
