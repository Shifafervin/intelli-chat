import { Link } from "react-router-dom";

function Home() {
    return (
        <div className="min-h-screen bg-slate-950 text-white">

            {/* Navigation */}
            <nav className="flex items-center justify-between border-b border-slate-800 bg-slate-950 px-8 py-5">
                <h1 className="text-2xl font-bold text-violet-400">
                    IntelliChat
                </h1>

                <div className="flex items-center gap-4">
                    <Link
                        to="/login"
                        className="font-medium text-slate-300 transition hover:text-violet-400"
                    >
                        Login
                    </Link>

                    <Link
                        to="/register"
                        className="rounded-lg bg-violet-600 px-5 py-2.5 font-semibold text-white transition hover:bg-violet-700"
                    >
                        Get Started
                    </Link>
                </div>
            </nav>

            {/* Hero Section */}
            <section className="mx-auto flex max-w-6xl flex-col items-center px-6 py-28 text-center">
                <span className="mb-6 rounded-full border border-violet-500/30 bg-violet-500/10 px-4 py-2 text-sm font-semibold text-violet-300">
                    AI-Powered Conversational Platform
                </span>

                <h2 className="max-w-4xl text-4xl font-bold leading-tight tracking-tight text-white md:text-6xl">
                    Meet Your Intelligent
                    <span className="text-violet-400"> AI Assistant</span>
                </h2>

                <p className="mt-6 max-w-2xl text-lg leading-8 text-slate-400">
                    Ask questions, explore ideas, and get intelligent responses.
                    Enjoy a seamless AI conversation experience with persistent
                    chat history and real-time streaming.
                </p>

                <div className="mt-9 flex flex-wrap justify-center gap-4">
                    <Link
                        to="/register"
                        className="rounded-xl bg-violet-600 px-8 py-3.5 font-semibold text-white shadow-lg shadow-violet-900/30 transition hover:bg-violet-700"
                    >
                        Start Chatting
                    </Link>

                    <Link
                        to="/login"
                        className="rounded-xl border border-slate-700 bg-slate-900 px-8 py-3.5 font-semibold text-slate-200 transition hover:bg-slate-800"
                    >
                        Sign In
                    </Link>
                </div>
            </section>

            {/* Features Section */}
            <section className="border-y border-slate-800 bg-slate-900 px-6 py-20">
                <div className="mx-auto max-w-6xl">
                    <div className="mb-12 text-center">
                        <h3 className="text-3xl font-bold text-white">
                            Everything You Need
                        </h3>
                        <p className="mt-3 text-slate-400">
                            Powerful features for a better AI conversation experience.
                        </p>
                    </div>

                    <div className="grid gap-6 md:grid-cols-3">
                        <div className="rounded-2xl border border-slate-800 bg-slate-950 p-7 shadow-sm">
                            <h4 className="text-xl font-semibold text-violet-300">
                                AI-Powered Responses
                            </h4>
                            <p className="mt-3 leading-7 text-slate-400">
                                Get helpful responses powered by Google's Gemini AI model.
                            </p>
                        </div>

                        <div className="rounded-2xl border border-slate-800 bg-slate-950 p-7 shadow-sm">
                            <h4 className="text-xl font-semibold text-violet-300">
                                Real-Time Streaming
                            </h4>
                            <p className="mt-3 leading-7 text-slate-400">
                                Watch AI responses appear as they are generated.
                            </p>
                        </div>

                        <div className="rounded-2xl border border-slate-800 bg-slate-950 p-7 shadow-sm">
                            <h4 className="text-xl font-semibold text-violet-300">
                                Persistent Chat History
                            </h4>
                            <p className="mt-3 leading-7 text-slate-400">
                                Create, revisit, rename, and manage your conversations.
                            </p>
                        </div>
                    </div>
                </div>
            </section>

            {/* Footer */}
            <footer className="bg-slate-950 px-6 py-6 text-center text-sm text-slate-500">
                © 2026 IntelliChat. AI-powered conversations made simple.
            </footer>

        </div>
    );
}

export default Home;