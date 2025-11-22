import { Router } from 'express';
import { 
    setStopSignal,
    getStats,
    getVictims,
    markPaid,
    exportCsv,
    getPayloads,
    downloadFile
} from '../controller/dashboard.js';
import { checkAuth } from '../middleware/auth.js'; // Import auth middleware

const router = Router();

// --- Apply Auth Middleware to ALL dashboard routes ---
router.use(checkAuth);

// --- Define Routes ---

// POST /api/dashboard/set-stop-signal (Note: Changed path slightly for consistency)
router.post('/set-stop-signal', setStopSignal);

// GET /api/dashboard/stats
router.get('/stats', getStats);

// GET /api/dashboard/victims
router.get('/victims', getVictims);

// POST /api/dashboard/mark-paid
router.post('/mark-paid', markPaid);

// GET /api/dashboard/export-csv
router.get('/export-csv', exportCsv);

// GET /api/dashboard/payloads
router.get('/payloads', getPayloads);

// GET /api/dashboard/download/:filename
router.get('/download/:filename', downloadFile);


export default router;
