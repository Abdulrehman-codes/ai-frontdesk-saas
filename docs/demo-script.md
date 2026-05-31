# Demo Script

Two pre-seeded tenants. Use the credentials below at the live URL.

## Tenant 1 — BrightSmile Dental Clinic
- Login: `demo-dental@example.com` / `Demo1234!`
- Widget: `https://<your-domain>/widget/demo?tenant=dental`

Sample questions to showcase RAG grounding:
1. "What does a teeth whitening session cost?"  
   → Agent answers "$350 per session" from KB; refuses to invent anything else.
2. "Do you accept Medicaid?"  
   → "We do NOT accept Medicaid or HMO-only plans."
3. "Can I book for next Monday at 10am?"  
   → Agent calls `check_availability` → `book_appointment` → confirms booking.
4. "Can I book Monday at the same time again?" (overlap test)  
   → Agent rejects: "That slot is already booked."

## Tenant 2 — HomeFixIt Handyman Services
- Login: `demo-handyman@example.com` / `Demo1234!`
- Widget: `https://<your-domain>/widget/demo?tenant=handyman`

Sample questions:
1. "What does plumbing work cost?"  
   → "$90/hour, minimum 1 hour."
2. "Do you work on Sundays?"  
   → "No Sunday service."
3. "I need someone for a faucet replacement on Saturday at 9am."  
   → Full booking flow + lead capture.

## Voice demo
1. Open the widget on desktop Chrome.
2. Click the microphone button.
3. Speak: "Hi, I need to book a dental cleaning for next Friday at 2pm."
4. The transcript appears and the agent responds.
