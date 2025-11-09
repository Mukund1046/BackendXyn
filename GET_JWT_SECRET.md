# How to Get Your Supabase JWT Secret

The JWT secret in your `.env` file needs to be updated with the correct value from Supabase.

## Steps:

1. **Go to Supabase Dashboard**
   - URL: https://supabase.com/dashboard/project/odcsjinnozhnlysivdji

2. **Navigate to Settings**
   - Click **Settings** (gear icon) in left sidebar
   - Click **API** under Project Settings

3. **Find JWT Secret**
   - Scroll down to **JWT Settings** section
   - Copy the **JWT Secret** (not the anon key!)
   - It looks like: `your-super-secret-jwt-token-with-at-least-32-characters-long`

4. **Update .env**
   - Open: `backend/.env`
   - Replace the `SUPABASE_JWT_SECRET` value with the copied secret
   - Save the file

## Current .env value needs update:
```bash
# Update this line in backend/.env:
SUPABASE_JWT_SECRET="paste-your-actual-jwt-secret-here"
```

## Why is this needed?
The JWT secret is used to verify that authentication tokens are legitimate and haven't been tampered with. Without the correct secret, the backend can't validate user sessions.

**Note**: Keep this secret secure! Never commit it to git or share it publicly.
