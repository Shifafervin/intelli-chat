import { describe, it, expect, beforeEach } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import { Provider } from "react-redux";
import { MemoryRouter } from "react-router-dom";
import { configureStore } from "@reduxjs/toolkit";

import Navbar from "./Navbar";
import authReducer from "../features/auth/authSlice";


describe("Navbar Component", () => {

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
    });

    const renderNavbar = () => {
        return render(
            <Provider store={store}>
                <MemoryRouter>
                    <Navbar />
                </MemoryRouter>
            </Provider>
        );
    };

    it("should display IntelliChat title", () => {
        renderNavbar();

        expect(
            screen.getByText("IntelliChat")
        ).toBeInTheDocument();
    });

    it("should display logged-in username", () => {
        renderNavbar();

        expect(
            screen.getByText("test_user")
        ).toBeInTheDocument();
    });

    it("should display Logout button", () => {
        renderNavbar();

        expect(
            screen.getByRole("button", { name: "Logout" })
        ).toBeInTheDocument();
    });

    it("should clear authentication when Logout is clicked", () => {
        renderNavbar();

        fireEvent.click(
            screen.getByRole("button", { name: "Logout" })
        );

        expect(store.getState().auth.isAuthenticated).toBe(false);
        expect(localStorage.getItem("token")).toBeNull();
    });

});