import axios from "axios";

const api = axios.create({
    baseURL: "http://127.0.0.1:8000",
    headers: {
        "Content-Type": "application/json",
    },
});

// Handle expired or invalid authentication
api.interceptors.response.use(
    (response) => response,

    (error) => {
        if (error.response?.status === 401) {
            localStorage.removeItem("token");

            // Redirect to login
            window.location.href = "/login";
        }

        return Promise.reject(error);
    }
);

export default api;