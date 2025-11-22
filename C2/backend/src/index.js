import express from 'express';
import cors from 'cors';
import 'dotenv/config';
import path from 'path'; // Needed for serving downloads
import { fileURLToPath } from 'url'; // Needed for __dirname in ES modules

// Import routes
import authRoutes from './routes/auth.js';
import clientRoutes from './routes/client.js'; // Renamed for clarity
import dashboardRoutes from './routes/dashboard.js';

// --- App Setup ---
const app = express();
const PORT = process.env.PORT || 5000;

// Helper for __dirname in ES modules
const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

// --- Middlewares ---
// 1. CORS: Allow requests from your frontend domain (adjust origin if needed)
const corsOptions = {
    origin: '*', // Allow all origins for now, restrict in production!
    methods: 'GET,POST,PUT,DELETE,OPTIONS',
    allowedHeaders: 'Content-Type,Authorization',
};
app.use(cors(corsOptions));

// 2. Body Parsers: Handle JSON and URL-encoded data
app.use(express.json({ limit: '10mb' })); // Increase JSON limit if needed
app.use(express.urlencoded({ extended: true, limit: '10mb' }));

// --- API Routes ---
app.use('/api/auth', authRoutes);               // Login endpoint
app.use('/cryptlock/includes/api', clientRoutes); // Endpoints for Python client
app.use('/api/dashboard', dashboardRoutes);     // Endpoints for React Dashboard

// --- Basic Root Route ---
app.get('/', (req, res) => {
    res.send('C2 Backend API is running!');
});

// --- Global Error Handler (Optional but Recommended) ---
app.use((err, req, res, next) => {
    console.error("Unhandled Error:", err.stack || err);
    res.status(500).json({ message: 'Something went wrong on the server!' });
});

// --- Start Server ---
app.listen(PORT, () => {
    console.log(`Server running on http://localhost:${PORT}`);
    console.log(`Uploads directory: ${path.resolve(__dirname, '../uploads')}`); // Log upload path
});
