// controllers/user.controller.js

const { v4: uuidv4 } = require('uuid');
const { setuser } = require('../utils/auth');
const User = require('../models/user.model');
const bcrypt = require('bcryptjs'); // <-- 1. Import bcrypt

async function handleUserSignUp(req, res, next) {
  try {
    const { name, email_id, password } = req.body;
    if (!name || !email_id || !password) return res.status(400).json({ success: false, message: 'Missing fields' });
    
    const existing = await User.findOne({ email_id });
    if (existing) return res.status(409).json({ success: false, message: 'Email already in use' });

    // --- START OF FIX ---
    // 2. Generate a "salt" and hash the password
    const salt = await bcrypt.genSalt(10);
    const hashedPassword = await bcrypt.hash(password, salt);

    // 3. Create the user with the HASHED password
    const user = await User.create({ 
        name, 
        email_id, 
        password: hashedPassword // <-- Store the hashed password, not the original
    });
    // --- END OF FIX ---

    // Don't send the password back in the response
    const userResponse = { id: user._id, name: user.name, email_id: user.email_id };
    return res.status(201).json({ success: true, user: userResponse });

  } catch (err) { next(err); }
}

// controllers/user.controller.js (continued)

async function handleUserLogin(req, res, next) {
  try {
    const { email_id, password } = req.body;
    if (!email_id || !password) return res.status(400).json({ success: false, message: 'Missing fields' });

    // --- START OF FIX ---
    // 1. Find the user by email ONLY
    const user = await User.findOne({ email_id });
    if (!user) {
        return res.status(401).json({ success: false, message: 'Invalid credentials' });
    }

    // 2. Compare the submitted password with the hashed password from the database
    const isMatch = await bcrypt.compare(password, user.password);
    if (!isMatch) {
        return res.status(401).json({ success: false, message: 'Invalid credentials' });
    }
    // --- END OF FIX ---
    
    const sessionId = uuidv4();
    setuser(sessionId, { id: user._id, name: user.name, email_id: user.email_id });
    res.cookie('uuid', sessionId, { httpOnly: true });

    return res.json({ success: true });
    
  } catch (err) { next(err); }
}

// Don't forget to export the corrected functions
module.exports = { handleUserSignUp, handleUserLogin };