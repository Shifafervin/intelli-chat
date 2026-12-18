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
        <nav className="flex items-center justify-between border-b border-slate-800 bg-slate-950 px-6 py-4 text-white">

            <h1 className="text-xl font-bold tracking-wide text-violet-400">
                IntelliChat
            </h1>

            <div className="flex items-center gap-4">
                <span className="text-sm font-medium text-slate-300">
                    {user?.username || user?.email}
                </span>

                <button
                    onClick={handleLogout}
                    className="rounded-lg bg-violet-600 px-5 py-2 font-semibold text-white shadow-md shadow-violet-950/30 transition duration-200 hover:bg-violet-700 active:scale-95"
                >
                    Logout
                </button>
            </div>
        </nav>
    );
}

export default Navbar;