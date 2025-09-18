// load environment variables from src/.env
require('dotenv').config({ path: __dirname + '/.env' });
const express = require('express');
const cookieParser = require('cookie-parser');
const path = require('path');

const connectDB = require('./db/connection');
const userRoutes = require('./routes/user.routes');
const auth = require('./middlewares/auth.middleware');
const errorHandler = require('./middlewares/error.middleware');

const app = express();
const PORT = process.env.PORT || 3000;

app.use(express.json());
app.use(cookieParser());
// support middleware exported as function or as { default: fn }
if (typeof auth === 'function') {
  app.use(auth);
} else if (auth && typeof auth.default === 'function') {
  app.use(auth.default);
} else {
  console.warn('auth middleware is not a function. Skipping auth middleware. Value:', auth);
}
// serve static frontend
// serve static frontend (public directory is one level up from src)
app.use(express.static(path.join(__dirname, '..', 'public')));
app.use('/api/users', userRoutes);

app.get('/', (req, res) => res.sendFile(path.join(__dirname, '..', 'public', 'index.html')));

// health endpoint
app.get('/health', (req, res) => {
  try {
    const mongoose = require('mongoose');
    const state = mongoose.connection && mongoose.connection.readyState;
    return res.json({ ok: true, mongooseState: state });
  } catch (err) {
    return res.status(500).json({ ok: false, error: err.message });
  }
});

// lightweight endpoint to return the currently attached user (from auth middleware)
app.get('/api/users/me', (req, res) => {
  if (!req.user) return res.status(401).json({ success: false, message: 'Not authenticated' });
  return res.json({ success: true, user: req.user });
});

app.use(errorHandler);

const start = async () => {
  const mongoUri = process.env.MONGO_URI || null;
  if (mongoUri) {
    await connectDB(mongoUri);
  } else {
    console.warn('MONGO_URI not set. DB not connected. Routes will still work but persistence is disabled.');
  }

  app.listen(PORT, () => console.log(`Server running on http://localhost:${PORT}`));
};

start();