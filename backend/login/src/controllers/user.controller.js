const { v4: uuidv4 } = require('uuid');
const { setuser } = require('../utils/auth');
const User = require('../models/user.model');

async function handleUserSignUp(req, res, next) {
  try {
    const { name, email_id, password } = req.body;
    if (!name || !email_id || !password) return res.status(400).json({ success: false, message: 'Missing fields' });
    const existing = await User.findOne({ email_id });
    if (existing) return res.status(409).json({ success: false, message: 'Email already in use' });
    const user = await User.create({ name, email_id, password });
    return res.status(201).json({ success: true, user });
  } catch (err) { next(err); }
}

async function handleUserLogin(req, res, next) {
  try {
    const { email_id, password } = req.body;
    if (!email_id || !password) return res.status(400).json({ success: false, message: 'Missing fields' });
    const user = await User.findOne({ email_id, password });
    if (!user) return res.status(401).json({ success: false, message: 'Invalid credentials' });
    const sessionId = uuidv4();
    setuser(sessionId, { id: user._id, name: user.name, email_id: user.email_id });
    res.cookie('uuid', sessionId, { httpOnly: true });
    return res.json({ success: true });
  } catch (err) { next(err); }
}

module.exports = { handleUserSignUp, handleUserLogin };