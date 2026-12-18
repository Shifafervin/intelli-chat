import { useDispatch, useSelector } from "react-redux";
import { useNavigate } from "react-router-dom";
import { logout } from "../features/auth/authSlice";

function Navbar() {
    const dispatch = useDispatch();
    const navigate = useNavigate();

    const { user } = useSelector((state) => state.auth);

    const handleLogout = () => {
        dispatch(logout());
        navigate("/login");
    };

    return (
        <nav className="flex justify-between items-center bg-gray-900 text-white px-6 py-4">
            <h1 className="text-xl font-bold">IntelliChat</h1>

            <div className="flex items-center gap-4">
                <span>{user?.username || user?.email}</span>

                <button
                    onClick={handleLogout}
                    className="bg-red-500 hover:bg-red-600 px-4 py-2 rounded"
                >
                    Logout
                </button>
            </div>
        </nav>
    );
}

export default Navbar;