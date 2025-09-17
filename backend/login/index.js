const express = require('express');
const cookieParser = require('cookie-parser');
const path = require('path');

const connectDB = require('./src/db/connection');
const userRoutes = require('./src/routes/user.routes');
const auth = require('./src/middlewares/auth.middleware');
const errorHandler = require('./src/middlewares/error.middleware');

const app = express();
const PORT = process.env.PORT || 3000;

app.use(express.json());
app.use(cookieParser());
app.use(auth);
// serve static frontend
app.use(express.static(path.join(__dirname, 'public')));
app.use('/api/users', userRoutes);

app.get('/', (req, res) => res.sendFile(path.join(__dirname, 'public', 'index.html')));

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