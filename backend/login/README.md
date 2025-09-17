# Backend Basic

Simple scaffold with folders: `controllers`, `models`, `middlewares`, `routes`, `utils`, and `db` connection.

Setup (PowerShell):

1. Install dependencies:

   npm install

2. (Optional) Set MongoDB connection string:

   $env:MONGO_URI = 'mongodb://localhost:27017/mydb'

3. Run:

   npm start

API:

- GET /api/users
- POST /api/users { name, email }

Files of interest:

- `src/models/user.model.js` - Mongoose model
- `src/controllers/user.controller.js` - CRUD handlers
- `src/routes/user.routes.js` - Routes mounted at `/api/users`
