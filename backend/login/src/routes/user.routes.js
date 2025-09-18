// Create a new file at routes/user.routes.js

import { Router } from 'express';
import { handleUserSignUp, handleUserLogin } from '../controllers/user.controller.js';

const router = Router();

// When a POST request comes to /signup, run the handleUserSignUp function
router.post('/signup', handleUserSignUp);

// When a POST request comes to /login, run the handleUserLogin function
router.post('/login', handleUserLogin);

export default router;