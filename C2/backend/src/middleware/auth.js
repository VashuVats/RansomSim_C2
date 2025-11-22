import jwt from 'jsonwebtoken';
import 'dotenv/config';

// Middleware to verify JWT token
export const checkAuth = (req, res, next) => {
  try {
    // Check if Authorization header exists
    const authHeader = req.headers.authorization;
    if (!authHeader || !authHeader.startsWith('Bearer ')) {
      throw new Error('No token provided');
    }
    
    // Extract token (remove "Bearer ")
    const token = authHeader.split(' ')[1];
    
    // Check if JWT_SECRET is set
    if (!process.env.JWT_SECRET) {
        console.error("FATAL ERROR: JWT_SECRET is not defined in .env");
        return res.status(500).json({ message: 'Server configuration error.' });
    }
    
    // Verify the token
    const decodedToken = jwt.verify(token, process.env.JWT_SECRET);
    
    // Attach user data to the request object
    req.userData = { userId: decodedToken.userId, username: decodedToken.username };
    
    // Proceed to the next middleware or route handler
    next();
  } catch (error) {
    console.error('Auth Middleware Error:', error.message);
    // If token is invalid or missing
    return res.status(401).json({ message: 'Authentication failed. Please log in.' });
  }
};
