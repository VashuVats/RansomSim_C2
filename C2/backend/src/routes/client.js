import { Router } from 'express';
import { 
    receiveKey, 
    uploadZip, 
    checkStopSignal 
} from '../controller/client.js';

const router = Router();

// POST /cryptlock/includes/api/receive-key
router.post('/receive-key', receiveKey);

// POST /cryptlock/includes/api/upload-zip
// Note: Multer middleware is applied inside the controller for better error handling
router.post('/upload-zip', uploadZip); 

// GET /cryptlock/includes/api/check-stop-signal
router.get('/check-stop-signal', checkStopSignal);

export default router;
