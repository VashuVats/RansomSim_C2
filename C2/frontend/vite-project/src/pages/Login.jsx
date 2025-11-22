import React, { useState } from 'react';
import { Terminal, LogIn, AlertTriangle } from 'lucide-react';
import { API_BASE_URL } from '../api.js';

// Base URL from Vite env via api.js
const API_URL = `${API_BASE_URL}/api/auth/login`;

function LoginPage({ onLoginSuccess }) {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState(null);
  const [isLoading, setIsLoading] = useState(false);

  const handleSubmit = async (event) => {
    event.preventDefault();
    setError(null); // Clear previous errors
    setIsLoading(true);

    try {
      const response = await fetch(API_URL, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ username, password }),
      });

      const data = await response.json();

      if (!response.ok) {
        // Handle errors from the backend (400, 401, 500)
        throw new Error(data.message || `HTTP error! status: ${response.status}`);
      }

      // --- Login Successful ---
      console.log('Login successful:', data);
      // Store the token (e.g., in localStorage)
      localStorage.setItem('authToken', data.token);
      localStorage.setItem('username', data.username); // Store username if needed
      
      // Call the function passed from App.jsx to update the state
      onLoginSuccess(data.token, data.username);

    } catch (err) {
      console.error('Login failed:', err);
      setError(err.message || 'Login failed. Please check credentials and connection.');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="flex items-center justify-center min-h-screen bg-gray-950 font-mono text-gray-300">
      <div className="w-full max-w-md p-8 space-y-8 bg-gray-900/80 backdrop-blur-md border border-green-500/30 rounded-lg shadow-lg shadow-green-500/10">
        <div className="text-center">
          <Terminal className="mx-auto h-12 w-12 text-green-400" />
          <h2 className="mt-6 text-3xl font-bold text-green-400">
            RansomC2 Access
          </h2>
          <p className="mt-2 text-sm text-gray-500">
            Authentication Required
          </p>
        </div>

        <form className="mt-8 space-y-6" onSubmit={handleSubmit}>
          {/* Error Display */}
          {error && (
            <div className="bg-red-900/50 border border-red-500/50 text-red-300 px-4 py-3 rounded-md flex items-center text-sm">
              <AlertTriangle className="h-5 w-5 mr-2" />
              <span>{error}</span>
            </div>
          )}

          <div className="rounded-md shadow-sm -space-y-px">
            <div>
              <label htmlFor="username" className="sr-only">Username</label>
              <input
                id="username"
                name="username"
                type="text"
                autoComplete="username"
                required
                className="appearance-none rounded-none relative block w-full px-3 py-3 border border-gray-700 bg-gray-800 placeholder-gray-500 text-gray-300 rounded-t-md focus:outline-none focus:ring-green-500 focus:border-green-500 focus:z-10 sm:text-sm"
                placeholder="Username"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                disabled={isLoading}
              />
            </div>
            <div>
              <label htmlFor="password" className="sr-only">Password</label>
              <input
                id="password"
                name="password"
                type="password"
                autoComplete="current-password"
                required
                className="appearance-none rounded-none relative block w-full px-3 py-3 border border-gray-700 bg-gray-800 placeholder-gray-500 text-gray-300 rounded-b-md focus:outline-none focus:ring-green-500 focus:border-green-500 focus:z-10 sm:text-sm"
                placeholder="Password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                disabled={isLoading}
              />
            </div>
          </div>

          <div>
            <button
              type="submit"
              disabled={isLoading}
              className={`group relative w-full flex justify-center py-3 px-4 border border-transparent text-sm font-medium rounded-md text-black bg-green-500 hover:bg-green-600 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-offset-gray-900 focus:ring-green-500
                          disabled:bg-gray-600 disabled:cursor-not-allowed disabled:text-gray-400 transition-all`}
            >
              <span className="absolute left-0 inset-y-0 flex items-center pl-3">
                <LogIn className={`h-5 w-5 ${isLoading ? 'text-gray-400' : 'text-green-800 group-hover:text-green-900'}`} aria-hidden="true" />
              </span>
              {isLoading ? 'Authenticating...' : 'Sign In'}
            </button>
          </div>
        </form>
         <p className="mt-2 text-center text-xs text-gray-600">
            v1.0.0 :: Secure Access Portal
         </p>
      </div>
    </div>
  );
}

export default LoginPage;