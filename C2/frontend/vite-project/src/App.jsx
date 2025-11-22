import React, { useState } from 'react';
// FIX: Adding .jsx extension explicitly
import Sidebar from './components/Sidebar.jsx'; 
import DashboardHome from './pages/DashboardHome.jsx';
import DataCollectionPage from './pages/DataCollectionPage.jsx';
import LoginPage from './pages/Login.jsx';
import { Menu } from 'lucide-react';
import { useAuth } from './context/AuthContext.jsx';

export default function App() {
  const [isSidebarOpen, setIsSidebarOpen] = useState(true);
  // State to manage which page is active
  const [activePage, setActivePage] = useState('Home');
  const { authToken, username, login, logout } = useAuth();

  const handleLoginSuccess = (token, user) => {
    login(token, user);
  };

  const handleLogout = () => {
    logout();
    setActivePage('Home');
  };

  // If not authenticated, show login page
  if (!authToken) {
    return (
      <LoginPage onLoginSuccess={handleLoginSuccess} />
    );
  }

  return (
    <div className="flex h-screen bg-gray-950 text-gray-300 font-mono overflow-hidden"> {/* Prevent body scroll */}
      <Sidebar
        isOpen={isSidebarOpen}
        username={username}
        onLogout={handleLogout}
        activePage={activePage}
        setActivePage={setActivePage}
      />
      {/* Main Content Area */}
      <main
        className={`flex-1 overflow-y-auto transition-all duration-300 ease-in-out
                    ${isSidebarOpen ? 'ml-56' : 'ml-20'}`}
      >
        <div className="p-4 md:p-8"> {/* Add padding here */}
            <div className="flex justify-between items-center mb-6">
                <h1 className="text-2xl md:text-3xl text-green-400">
                Welcome back, <span className="text-cyan-400 font-bold">root!</span>
                </h1>
                <button
                onClick={() => setIsSidebarOpen(!isSidebarOpen)}
                className="p-2 rounded-lg bg-gray-800/50 text-green-400 hover:bg-green-500/10"
                >
                <Menu className="h-6 w-6" />
                </button>
            </div>

            {/* Conditional Rendering based on activePage state */}
            {activePage === 'Home' && <DashboardHome />}
            {activePage === 'Data Collection' && <DataCollectionPage />}
        </div>
      </main>
    </div>
  );
}
