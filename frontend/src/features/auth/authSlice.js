import { createSlice, createAsyncThunk } from "@reduxjs/toolkit";
import api from "../../services/api";

// Login user
export const loginUser = createAsyncThunk(
    "auth/loginUser",
    async (credentials, { rejectWithValue }) => {
        try {
            const response = await api.post("/users/login", credentials);

            const token = response.data.access_token;

            // Fetch logged-in user's profile
            const userResponse = await api.get("/users/me", {
                headers: {
                    Authorization: `Bearer ${token}`,
                },
            });

            // Save token in browser storage
            localStorage.setItem("token", token);

            return {
                token,
                user: userResponse.data,
            };

        } catch (error) {
            return rejectWithValue(
                error.response?.data?.detail || "Login failed"
            );
        }
    }
);


// Register user
export const registerUser = createAsyncThunk(
    "auth/registerUser",
    async (userData, { rejectWithValue }) => {
        try {
            const response = await api.post("/users/register", userData);
            return response.data;

        } catch (error) {
            return rejectWithValue(
                error.response?.data?.detail || "Registration failed"
            );
        }
    }
);


const authSlice = createSlice({
    name: "auth",

    initialState: {
        user: null,
        token: localStorage.getItem("token"),
        isAuthenticated: !!localStorage.getItem("token"),
        loading: false,
        error: null,
    },

    reducers: {
        logout: (state) => {
            state.user = null;
            state.token = null;
            state.isAuthenticated = false;
            localStorage.removeItem("token");
        },
    },

    extraReducers: (builder) => {

        // Login
        builder
            .addCase(loginUser.pending, (state) => {
                state.loading = true;
                state.error = null;
            })

            .addCase(loginUser.fulfilled, (state, action) => {
                state.loading = false;
                state.user = action.payload.user;
                state.token = action.payload.token;
                state.isAuthenticated = true;
            })

            .addCase(loginUser.rejected, (state, action) => {
                state.loading = false;
                state.error = action.payload;
            });

        // Registration
        builder
            .addCase(registerUser.pending, (state) => {
                state.loading = true;
                state.error = null;
            })

            .addCase(registerUser.fulfilled, (state) => {
                state.loading = false;
            })

            .addCase(registerUser.rejected, (state, action) => {
                state.loading = false;
                state.error = action.payload;
            });
    },
});

export const { logout } = authSlice.actions;

export default authSlice.reducer;