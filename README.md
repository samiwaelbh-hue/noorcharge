# NoorCharge – Cloud-Based Phone Charging Points Directory for Gaza

Course project prototype. A simple, light website that helps people in Gaza
find phone-charging points: area, location, price, working hours, and
current status (available / crowded / closed).

## Group members
1. Sami Wael Sami Baslah – 120232736
2. Ali Hassan Issa Haniyeh – 120235442
3. Anas Ahmed Awadallah – 120251303

## What it does
- Mobile-friendly page to view and search charging points by area.
- REST API with create, read, update, and delete endpoints.
- Database with 50 sample charging points (sample data only).
- Only an admin can add, edit, or delete points.

## API endpoints
| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/points` | List points (optional `?area=` and `?status=`) |
| GET | `/api/points/<id>` | One point |
| POST | `/api/points` | Add a point (admin) |
| PUT | `/api/points/<id>` | Update a point (admin) |
| DELETE | `/api/points/<id>` | Delete a point (admin) |

Admin requests send the header `X-Admin-Password` with the password set in
the `ADMIN_PASSWORD` environment variable.

## How to run locally
No extra libraries are needed, only Python 3:

```bash
ADMIN_PASSWORD=my-secret python3 app.py
```

Then open http://localhost:8080

## How to run with Docker
```bash
docker build -t noorcharge .
docker run -p 8080:8080 -e ADMIN_PASSWORD=my-secret noorcharge
```

## Cloud plan
Deploy the container on a cloud provider (AWS, Microsoft Azure, or Google
Cloud) using a free tier or student account, with HTTPS, a budget alert,
and automatic backup of the database.
