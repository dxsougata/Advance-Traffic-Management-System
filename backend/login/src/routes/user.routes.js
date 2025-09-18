const express = require('express');
const { handleUserSignUp, handleUserLogin } = require('../controllers/user.controller');

const router = express.Router();

// POST /api/users  -> signup
router.post('/', handleUserSignUp);

// POST /api/users/login -> login
router.post('/login', handleUserLogin);

module.exports = router;