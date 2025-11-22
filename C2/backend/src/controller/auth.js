import pool from '../db.js';
import bcrypt from 'bcryptjs';
import jwt from 'jsonwebtoken';
import 'dotenv/config';

export const loginUser = async (req, res) => {
  const { username, password } = req.body;

  // Basic input validation
  if (!username || !password) {
    return res.status(400).json({ message: 'Username and password are required.' });
  }
   // Check if JWT_SECRET is set
    if (!process.env.JWT_SECRET) {
        console.error("FATAL ERROR: JWT_SECRET is not defined in .env");
        return res.status(500).json({ message: 'Server configuration error.' });
    }

  try {
    // Find user by username
    const userQuery = await pool.query(
      'SELECT id, username, password_hash FROM users WHERE username = $1',
      [username]
    );

    const user = userQuery.rows[0];

    // Check if user exists
    if (!user) {
      // Use a generic message to prevent username enumeration
      return res.status(401).json({ message: 'Invalid credentials.' });
    }

    // Compare provided password with the stored hash
    const isPasswordMatch = await bcrypt.compare(password, user.password_hash);

    if (!isPasswordMatch) {
      return res.status(401).json({ message: 'Invalid credentials.' });
    }

    // Generate JWT token upon successful login
    const token = jwt.sign(
      { userId: user.id, username: user.username },
      process.env.JWT_SECRET,
      { expiresIn: '1h' } // Token expires in 1 hour
    );

    // Send success response with token
    res.status(200).json({
      message: 'Login successful!',
      token: token,
      username: user.username // Include username for frontend display
    });
  } catch (error) {
    console.error('Login Error:', error);
    res.status(500).json({ message: 'Server error during login.' });
  }
};