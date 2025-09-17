const mongoose = require('mongoose');

const connectDB = async (uri) => {
  if (!uri) return Promise.resolve();
  try {
    await mongoose.connect(uri, {
      // mongoose v6+ no longer needs these options but kept for safety
      useNewUrlParser: true,
      useUnifiedTopology: true,
    });
    console.log('MongoDB connected');
  } catch (err) {
    console.error('MongoDB connection error:', err.message);
    throw err;
  }
};

module.exports = connectDB;
