import pool from '../db.js';
import multer from 'multer';
import path from 'path';
import fs from 'fs'; // To check directory existence

// --- Multer Configuration ---
const UPLOADS_DIR = 'uploads/';

// Ensure uploads directory exists
if (!fs.existsSync(UPLOADS_DIR)){
    fs.mkdirSync(UPLOADS_DIR, { recursive: true });
    console.log(`Created uploads directory at: ${path.resolve(UPLOADS_DIR)}`);
}

const storage = multer.diskStorage({
  destination: (req, file, cb) => {
    cb(null, UPLOADS_DIR);
  },
  filename: (req, file, cb) => {
    const machine_id = req.body.machine_id || 'unknown_machine';
    // Sanitize machine_id to prevent path traversal issues
    const safe_machine_id = machine_id.replace(/[^a-zA-Z0-9_-]/g, '_');
    const uniqueFilename = `${safe_machine_id}_${Date.now()}${path.extname(file.originalname)}`;
    cb(null, uniqueFilename);
  }
});

// Configure multer instance
export const upload = multer({
  storage: storage,
  limits: { fileSize: 1024 * 1024 * 1024 * 5 }, // Example: Limit file size to 5GB
  fileFilter: (req, file, cb) => {
    // Basic filter: accept only .zip files
    if (path.extname(file.originalname).toLowerCase() !== '.zip') {
      return cb(new Error('Only .zip files are allowed!'), false);
    }
    cb(null, true);
  }
}).single('zipfile'); // Field name must match Python client

// --- Route Handlers ---

// 1. Receive Key (/cryptlock/includes/api/receive_key.php)
export const receiveKey = async (req, res) => {
  const { machine_id, encryption_key } = req.body;

  if (!machine_id || !encryption_key) {
    return res.status(400).json({
      success: false,
      message: 'Machine ID and encryption key are required.',
    });
  }

  try {
    const sql = `
      INSERT INTO machine_keys (machine_id, encryption_key) 
      VALUES ($1, $2)
      ON CONFLICT (machine_id) DO UPDATE SET encryption_key = EXCLUDED.encryption_key, received_date = CURRENT_TIMESTAMP
    `; // Update if machine_id already exists
    await pool.query(sql, [machine_id, encryption_key]);
    
    res.status(201).json({ success: true, message: 'Data received successfully' });

  } catch (error) {
    console.error('Failed to receive key:', error);
    res.status(500).json({ success: false, message: 'An error occurred while saving the key' });
  }
};

// 2. Upload Zip (/cryptlock/includes/api/upload_zip.php)
export const uploadZip = async (req, res) => {
  // Multer error handling comes first
  upload(req, res, async (err) => {
    if (err instanceof multer.MulterError) {
      // A Multer error occurred (e.g., file size limit exceeded)
      console.error('Multer Error:', err);
      return res.status(400).json({ success: false, message: `File upload error: ${err.message}` });
    } else if (err) {
      // An unknown error occurred (e.g., file type filter)
      console.error('Unknown Upload Error:', err);
      return res.status(400).json({ success: false, message: err.message || 'An unknown error occurred during upload.' });
    }

    // If upload middleware succeeded:
    if (!req.file) {
      return res.status(400).json({ success: false, message: 'No zip file uploaded or field name is incorrect (must be "zipfile").' });
    }

    const machine_id = req.body.machine_id;
    const zip_filename = req.file.filename;

    if (!machine_id) {
      // If machine_id is missing, we might want to delete the orphaned file
      try {
        fs.unlinkSync(req.file.path);
        console.warn(`Deleted orphaned file: ${req.file.path}`);
      } catch (unlinkErr) {
        console.error(`Error deleting orphaned file ${req.file.path}:`, unlinkErr);
      }
      return res.status(400).json({ success: false, message: 'Machine ID is required with the file upload.' });
    }

    // Update the database record with the filename
    try {
      const sql = 'UPDATE machine_keys SET zip_filename = $1 WHERE machine_id = $2';
      const result = await pool.query(sql, [zip_filename, machine_id]);

      if (result.rowCount === 0) {
         // If machine_id doesn't exist, delete the file
          try {
            fs.unlinkSync(req.file.path);
            console.warn(`Deleted file for non-existent machine ID ${machine_id}: ${req.file.path}`);
          } catch (unlinkErr) {
            console.error(`Error deleting file for non-existent machine ID ${req.file.path}:`, unlinkErr);
          }
        return res.status(404).json({ success: false, message: 'Machine ID not found in database. File not linked.' });
      }

      console.log(`Received file '${zip_filename}' for machine: ${machine_id}`);
      res.status(200).json({ 
        success: true, 
        message: 'File uploaded and linked successfully.',
        filename: zip_filename 
      });

    } catch (dbError) {
      console.error('Database error linking zip file:', dbError);
      // Attempt to delete the file if DB update fails
      try {
        fs.unlinkSync(req.file.path);
         console.warn(`Deleted file due to DB error: ${req.file.path}`);
      } catch (unlinkErr) {
         console.error(`Error deleting file after DB error ${req.file.path}:`, unlinkErr);
      }
      res.status(500).json({ success: false, message: 'Database error linking file.' });
    }
  }); // End of upload middleware callback
};


// 3. Check Stop Signal (/cryptlock/includes/api/check_stop_signal.php)
export const checkStopSignal = async (req, res) => {
  const { machine_id } = req.query; // Get from query parameters

  if (!machine_id) {
    return res.status(400).json({ error: 'Machine ID not provided.' });
  }

  try {
    const sql = 'SELECT stop_signal FROM machine_keys WHERE machine_id = $1';
    const result = await pool.query(sql, [machine_id]);

    let stop_signal = 0; // Default to 0 (don't stop)

    if (result.rows.length > 0) {
      stop_signal = result.rows[0].stop_signal;
    } else {
        console.warn(`Stop signal check for unknown machine_id: ${machine_id}`);
        // Return 0 if machine doesn't exist? Or an error? Returning 0 for now.
    }

    res.status(200).json({ stop_signal: stop_signal });

  } catch (error) {
    console.error(`Failed to check stop signal for ${machine_id}:`, error);
    res.status(500).json({ error: 'Database error checking stop signal' });
  }
};