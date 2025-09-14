from django.contrib.auth import get_user_model
User = get_user_model()

users = [
    {'username': 'alice', 'email': 'alice.martin@example.com', 'first_name': 'Alice', 'last_name': 'Martin', 'password': 'test1234'},
    {'username': 'bob', 'email': 'bob.durand@example.com', 'first_name': 'Bob', 'last_name': 'Durand', 'password': 'test1234'},
    {'username': 'carol', 'email': 'carol.dupuis@example.com', 'first_name': 'Carol', 'last_name': 'Dupuis', 'password': 'test1234'},
]

for u in users:
    if not User.objects.filter(username=u['username']).exists():
        user = User.objects.create_user(
            username=u['username'],
            email=u['email'],
            first_name=u['first_name'],
            last_name=u['last_name'],
            password=u['password']
        )
        print(f"Utilisateur créé : {user.username}")
    else:
        print(f"Utilisateur déjà existant : {u['username']}")
