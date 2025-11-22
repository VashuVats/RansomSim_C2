import React from 'react';
import { Home, Database, LogOut, Users, Terminal } from 'lucide-react';

function Sidebar({ isOpen, activePage, setActivePage, username, onLogout }) {
  const navItems = [
    { name: 'Home', icon: Home, href: '#' },
    { name: 'Data Collection', icon: Database, href: '#' },
    { name: 'Logout', icon: LogOut, href: '#' },
  ];

  return (
    <aside
      className={`bg-gray-900/80 backdrop-blur-md border-r border-green-500/20 flex flex-col fixed h-full z-10
                 transition-all duration-300 ease-in-out
                 ${isOpen ? 'w-56' : 'w-20'}`}
    >
      {/* Logo */}
      <div className="flex items-center justify-between h-20 border-b border-green-500/20 shadow-lg shadow-green-500/5 px-4">
        <div className="flex items-center">
          <Terminal className="text-green-400 h-8 w-8" />
          <span
            className={`text-2xl font-bold text-green-400 ml-2 transition-opacity ${
              isOpen ? 'opacity-100' : 'opacity-0 hidden'
            }`}
          >
            CryptoC2
          </span>
        </div>
      </div>

      {/* User */}
      <div
        className={`text-center p-5 border-b border-green-500/20 transition-all ${
          isOpen ? 'opacity-100' : 'opacity-0 hidden'
        }`}
      >
        <div className="w-20 h-20 rounded-full mx-auto mb-2 bg-green-900/30 border-2 border-green-400 flex items-center justify-center">
          <Users className="w-10 h-10 text-green-400" />
        </div>
        <span className="text-xl text-gray-200">{username || 'root'}</span>
      </div>

      {/* Navigation */}
      <nav className="flex-1 p-4 space-y-2">
        {navItems.map((item) => (
          <button
            key={item.name}
            onClick={() => {
              if (item.name !== 'Logout') {
                setActivePage(item.name);
              } else if (typeof onLogout === 'function') {
                onLogout();
              }
            }}
            className={`w-full flex items-center px-4 py-3 rounded-lg text-gray-300
                        hover:bg-green-500/10 hover:text-green-300 transition-all
                        ${isOpen ? '' : 'justify-center'}
                        ${activePage === item.name ? 'bg-green-500/10 text-green-300' : ''}`}
          >
            <item.icon className={`h-5 w-5 ${isOpen ? 'mr-3' : 'mr-0'}`} />
            <span className={isOpen ? 'block' : 'hidden'}>{item.name}</span>
          </button>
        ))}
      </nav>

      {/* Footer */}
      <div
        className={`p-4 border-t border-green-500/20 text-center text-xs text-gray-600 transition-opacity ${
          isOpen ? 'opacity-100' : 'opacity-0 hidden'
        }`}
      >
        <p>v1.0.0 :: Status: <span className="text-green-500">Online</span></p>
      </div>
    </aside>
  );
}

export default Sidebar;

