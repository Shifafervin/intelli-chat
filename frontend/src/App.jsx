import { Routes, Route, Navigate } from "react-router-dom";

import Login from "./pages/Login";
import Register from "./pages/Register";
import ProtectedRoute from "./components/ProtectedRoute";
import Chat from "./pages/Chat";


function App() {
    return (
        <Routes>
            <Route path="/" element={<h1>IntelliChat Home</h1>} />

            <Route path="/login" element={<Login />} />

            <Route path="/register" element={<Register />} />

           <Route
                path="/chat"
                element={
                    <ProtectedRoute>
                        <Chat />
                    </ProtectedRoute>
                }
            />

            <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
    );
}

export default App;