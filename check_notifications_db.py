import sqlite3

# Connexion à la base de données SQLite
conn = sqlite3.connect('db.sqlite3')
cursor = conn.cursor()

print("=== VÉRIFICATION BASE DE DONNÉES ===")

# Vérifier si la table notifications existe
cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name LIKE '%notification%';")
tables = cursor.fetchall()
print(f"Tables notifications trouvées: {tables}")

# Compter les notifications
cursor.execute("SELECT COUNT(*) FROM notifications_notification;")
total_notifications = cursor.fetchone()[0]
print(f"Total notifications: {total_notifications}")

# Vérifier les utilisateurs
cursor.execute("SELECT COUNT(*) FROM auth_user;")
total_users = cursor.fetchone()[0]
print(f"Total utilisateurs: {total_users}")

# Afficher quelques notifications
print("\n=== ÉCHANTILLON NOTIFICATIONS ===")
cursor.execute("""
    SELECT n.id, u.username, n.verb, n.status, n.created_at 
    FROM notifications_notification n 
    JOIN auth_user u ON n.user_id = u.id 
    ORDER BY n.created_at DESC 
    LIMIT 10;
""")
notifications = cursor.fetchall()

for notif in notifications:
    print(f"ID: {notif[0]} | User: {notif[1]} | Message: {notif[2][:50]} | Status: {notif[3]} | Date: {notif[4]}")

# Vérifier les utilisateurs spécifiques
print("\n=== UTILISATEURS ET LEURS NOTIFICATIONS ===")
cursor.execute("""
    SELECT u.username, u.first_name, u.last_name, COUNT(n.id) as notif_count
    FROM auth_user u 
    LEFT JOIN notifications_notification n ON u.id = n.user_id 
    GROUP BY u.id, u.username, u.first_name, u.last_name
    ORDER BY notif_count DESC;
""")
user_stats = cursor.fetchall()

for user_stat in user_stats:
    print(f"User: {user_stat[0]} ({user_stat[1]} {user_stat[2]}) - {user_stat[3]} notifications")

conn.close()
