# Google sign-in

The default is disabled. Email authentication remains independent. No third-party script loads in the disabled state.

1. In a Google Cloud project you control, configure Google Identity Services for a Web application. Register the exact authorized JavaScript origin including its port. For local development use `http://localhost:3000`. Other origins require HTTPS and must meet Google's domain requirements. Plain HTTP on a LAN IP is unsupported.
2. Set `GOOGLE_CLIENT_ID` in the API environment to that web client ID. Set `APP_PUBLIC_URL` to the same origin and keep the CORS origins explicit. Never put a client secret in the web app. This flow needs no client secret.
3. Restart the API. Visit the same registered origin and open the login or registration page. Check the official popup using a test account, confirm session revocation after logout and sign back in. No redirect URI or external token storage is required for this popup flow.

The server verifies Google's signature, expiration, audience, issuer, authoritative verified email (Gmail or Workspace) and a single-use nonce bound to a five-minute HttpOnly browser cookie. The durable key is the Google subject. A changed email or disabled identity fails closed. Email collisions require the original login method. Automatic merging and account linking are disabled. A Google-created account receives a random inaccessible password hash. A verified password recovery email can establish a local password where mail delivery is configured.

CI tests mock provider responses and cannot establish real consent, domain registration or live authentication. Provider setup reference: https://developers.google.com/identity/gsi/web/guides/get-google-api-clientid
