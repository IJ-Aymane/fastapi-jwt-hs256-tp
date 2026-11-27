# TP — Sécuriser l'accès à une API avec JWT HS256

## Informations générales

- **Durée estimée** : 1 h 45 à 2 h
- **Technologies** : Ubuntu, Python 3, FastAPI, Uvicorn, PyJWT, requests
- **Application réelle** : portail d'entreprise ou API métier protégée
- **Objectifs** : authentification, génération d'un JWT, expiration, autorisation par rôle et détection de falsification

Cette mini-API permet à deux utilisateurs de se connecter. Alice possède le rôle `analyst` et peut consulter son profil ainsi que les rapports. Bob possède le rôle `viewer` et peut consulter son profil, mais pas la route `/reports`.

## 1. Contexte professionnel

Une entreprise expose une API interne à ses collaborateurs. Un utilisateur s'authentifie d'abord avec un identifiant et un mot de passe. Après authentification, le serveur lui délivre un JWT. Le client présente ensuite ce jeton dans chaque requête protégée.

L'API vérifie :

1. la signature du jeton avec le secret partagé ;
2. sa date d'expiration ;
3. les rôles autorisés à accéder à la route demandée.

## 2. Architecture

```text
Client / navigateur
  |
  | 1. POST /login avec username et password
  v
API FastAPI
  |
  | 2. Vérification des identifiants puis création d'un JWT signé HS256
  v
JWT = header.payload.signature
  |
  | 3. Authorization: Bearer <token>
  v
GET /profile ou GET /reports
  |
  | Vérification de la signature, de exp et du rôle
  v
Réponse 200, 401 ou 403
```

## 3. Structure d'un JWT

Un JWT contient trois parties séparées par des points :

```text
header.payload.signature
```

| Partie | Exemple | Rôle |
|---|---|---|
| Header | `{"alg":"HS256","typ":"JWT"}` | Indique l'algorithme et le type de jeton |
| Payload | `{"sub":"alice","role":"analyst","exp":...}` | Contient les claims applicatifs |
| Signature | HMAC-SHA256(header.payload, SECRET) | Protège l'intégrité du jeton |

### HS256

**HS256** signifie **HMAC-SHA256** : la signature est calculée avec une fonction HMAC utilisant SHA-256 et un secret partagé entre le serveur qui signe le jeton et celui qui le vérifie.

### Signature et chiffrement

JWT signifie que le jeton est signé, pas nécessairement chiffré. Le header et le payload sont encodés en **Base64URL** : ils peuvent être lus et décodés sans connaître le secret. La signature sert uniquement à détecter toute modification et à confirmer que le jeton provient d'un serveur ayant le secret.

## 4. Installation

Depuis la racine du projet :

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install -r requirements-dev.txt
```

Pour quitter l'environnement virtuel :

```bash
deactivate
```

## 5. Lancement de l'application

Avec l'environnement virtuel activé :

```bash
uvicorn server:app --reload --host 127.0.0.1 --port 8000
```

Documentation interactive Swagger : <http://127.0.0.1:8000/docs>

Alternative avec Docker :

```bash
docker compose up --build
```

## 6. Utilisateurs

| Utilisateur | Mot de passe | Rôle |
|---|---|---|
| `alice` | `alice123` | `analyst` |
| `bob` | `bob123` | `viewer` |

## 7. Créer un nouvel utilisateur avec `/register`

L'API permet maintenant de créer des utilisateurs depuis Swagger ou avec `requests`.

### Exemple via Swagger

1. Ouvre <http://127.0.0.1:8000/docs>.
2. Développe `POST /register`.
3. Clique sur **Try it out**.
4. Utilise ce JSON :

```json
{
  "username": "charlie",
  "password": "charlie123",
  "role": "viewer"
}
```

Le rôle peut être `viewer` ou `analyst`. Une réponse réussie utilise le code HTTP `201 Created`.

### Exemple avec Python

```python
import requests

response = requests.post(
    "http://127.0.0.1:8000/register",
    json={
        "username": "charlie",
        "password": "charlie123",
        "role": "viewer",
    },
)

print(response.status_code)
print(response.json())
```

Les contrôles suivants sont effectués :

- le nom doit contenir au moins 3 caractères ;
- le mot de passe doit contenir au moins 6 caractères ;
- le rôle doit être `viewer` ou `analyst` ;
- un nom déjà utilisé retourne `409 Conflict`.

Les utilisateurs créés sont conservés en mémoire. Ils restent disponibles tant que le serveur ne redémarre pas. Dans une application réelle, il faudrait les enregistrer dans une base de données et hacher les mots de passe avec Argon2 ou bcrypt.

## 8. Fichiers du projet

- `server.py` : API FastAPI, login, création du JWT et vérification des routes.
- `client.py` : teste les connexions Alice/Bob et l'accès aux deux routes.
- `test_expiration.py` : crée un jeton valable 10 secondes puis vérifie son expiration.
- `attack_tamper.py` : modifie localement le payload et vérifie que la signature devient invalide.
- `tests/test_jwt.py` : tests automatisés.

## 9. Tester le login

Le script suivant est réalisé dans `client.py` :

```python
import requests

BASE_URL = "http://127.0.0.1:8000"

response = requests.post(
    BASE_URL + "/login",
    json={
        "username": "alice",
        "password": "alice123",
    },
)

print(response.status_code)
print(response.json())
```

Exécution :

```bash
python client.py
```

Résultat attendu pour Alice : `HTTP 200` et un champ `access_token` contenant le JWT.

Le mot de passe est vérifié une seule fois lors du login. Après authentification, le client envoie le token. Cela évite d'envoyer le mot de passe à chaque requête.

## 10. Utiliser le JWT pour `/profile`

```python
login = requests.post(
    "http://127.0.0.1:8000/login",
    json={"username": "alice", "password": "alice123"},
)

token = login.json()["access_token"]
headers = {"Authorization": "Bearer " + token}

response = requests.get(
    "http://127.0.0.1:8000/profile",
    headers=headers,
)

print(response.status_code)
print(response.json())
```

- `sub` représente le sujet du token, ici le nom de l'utilisateur : `alice` ou `bob`.
- `role` représente le rôle autorisant ou limitant certains accès.
- `exp` représente la date d'expiration du jeton.
- `iat` représente la date de création du jeton.

## 11. Tester les rôles

Alice peut accéder à `/reports` :

```text
GET /reports avec le token d'Alice
→ 200 OK
```

Bob ne peut pas accéder à `/reports` :

```text
POST /login avec bob / bob123
GET /reports avec le token de Bob
→ 403 Forbidden
```

L'API vérifie le claim `role` du JWT. Bob est `viewer`, donc il n'appartient pas à la liste des rôles autorisés.

| Code HTTP | Signification dans le TP |
|---|---|
| `401 Unauthorized` | Absence de jeton, jeton expiré, jeton invalide ou identifiants incorrects |
| `403 Forbidden` | Utilisateur authentifié, mais sans rôle suffisant pour cette route |

## 12. Tester l'expiration

Par défaut, le serveur crée un jeton valable 10 minutes :

```python
expires_seconds=10 * 60
```

Pour tester l'expiration rapidement, `test_expiration.py` crée un jeton valable 10 secondes, attend 11 secondes, puis appelle `/profile`.

```bash
python test_expiration.py
```

Résultat attendu :

```text
/profile après expiration → status=401
{"detail":"Token expired"}
```

Un JWT doit avoir une durée de vie limitée pour réduire les conséquences du vol d'un jeton : plus sa durée est courte, moins l'attaquant dispose de temps pour l'utiliser.

## 13. Tester la falsification du token

Le script `attack_tamper.py` réalise les étapes suivantes :

1. il se connecte avec Bob ;
2. il décode localement le header et le payload ;
3. il modifie le rôle `viewer` en `admin` ;
4. il conserve la même ancienne signature ;
5. il envoie le jeton modifié à `/reports`.

Exécution :

```bash
python attack_tamper.py
```

Résultat attendu :

```text
/reports avec token falsifié → status=401
{"detail":"Invalid token"}
```

Le payload peut être lu sans connaître la clé parce qu'il est simplement encodé en Base64URL. Cependant, toute modification du payload change le contenu signé. Comme l'attaquant ne connaît pas le secret, il ne peut pas recalculer une signature valide.

Si l'attaquant vole le secret `SECRET`, il peut créer ou modifier n'importe quel JWT HS256. Le secret doit donc rester confidentiel, être placé dans une variable d'environnement ou un gestionnaire de secrets et être changé après une fuite.

## 14. Commandes de test

Avec le serveur lancé :

```bash
python client.py
python test_expiration.py
python attack_tamper.py
python -m pytest -q
```

Pour modifier l'expiration, utilisez `create_token` dans `server.py` :

```python
access_token = create_token(data.username, user["role"], expires_seconds=10)
```

Ou pour 10 minutes :

```python
access_token = create_token(data.username, user["role"], expires_seconds=600)
```

## 15. Questions

### Questions du TP

**Que signifie HS256 ?**  
HS256 signifie HMAC-SHA256, une signature HMAC utilisant SHA-256 et une clé secrète partagée.

**Le contenu du JWT est-il chiffré ?**  
Non. Le header et le payload sont encodés en Base64URL mais ils restent lisibles. Seule la signature protège l'intégrité.

**Pourquoi le mot de passe n'est-il pas renvoyé à chaque requête ?**  
Le login vérifie une fois le mot de passe. Ensuite, le JWT est présenté comme preuve d'authentification et évite de transmettre le mot de passe continuellement.

**Que contient le claim `sub` ?**  
Il contient l'identifiant ou le sujet concerné par le jeton, ici le nom de l'utilisateur.

**Que contient le claim `role` ?**  
Il contient le rôle applicatif utilisé pour autoriser ou refuser certaines routes.

**Pourquoi un JWT doit-il avoir une durée de vie limitée ?**  
Il limite l'impact d'un jeton volé ou perdu et oblige à renouveler régulièrement les accès.

**Pourquoi peut-on lire le payload sans connaître la clé ?**  
Parce que Base64URL est un encodage et non un chiffrement.

**Pourquoi ne peut-on pas modifier `role` sans invalider la signature ?**  
Toute modification du payload change les données d'entrée de la signature. La nouvelle signature ne correspond plus à celle calculée par le serveur sans secret.

**Que se passe-t-il si l'attaquant vole le secret ?**  
Il peut signer un jeton forgé avec n'importe quel sujet, rôle ou durée d'expiration.

**Quelle différence existe entre HTTP 401 et HTTP 403 ?**  
401 indique un problème d'identité ou un jeton invalide/expiré. 403 signifie que l'identité est connue, mais que l'utilisateur n'a pas les droits nécessaires.

### Questions finales

1. **Quelle est la structure d'un JWT ?**  
Header, payload et signature, séparés par des points.

2. **Que signifie HS256 ?**  
HMAC-SHA256 avec une clé secrète partagée.

3. **Pourquoi parle-t-on de signature et non de chiffrement ?**  
La signature vérifie l'intégrité et l'origine du contenu ; elle ne rend pas le payload secret.

4. **Pourquoi le payload peut-il être lu par le client ?**  
Il est encodé en Base64URL, ce qui permet facilement de le décoder.

5. **Quel est le rôle du secret dans HS256 ?**  
Il sert à créer et vérifier la signature du jeton.

6. **À quoi sert le claim `exp` ?**  
Il indique la date après laquelle le token ne doit plus être accepté.

7. **À quoi sert le claim `sub` ?**  
Il identifie le sujet du jeton, généralement l'utilisateur.

8. **Comment l'API décide-t-elle que Bob n'a pas accès à `/reports` ?**  
Elle vérifie le claim `role` après la validation du JWT. Avec `viewer`, Bob ne fait pas partie des rôles autorisés.

9. **Quelle différence existe entre authentification et autorisation ?**  
L'authentification vérifie qui est l'utilisateur. L'autorisation vérifie ce que cet utilisateur est permis de faire.

10. **Pourquoi HTTPS reste-t-il nécessaire avec JWT ?**  
HTTPS protège les jetons, identifiants et données contre l'interception sur le réseau. Un JWT ne protège pas la communication en transit.

## 16. Mise en perspective réelle

- Portail collaborateur d'entreprise.
- API mobile.
- Back-office d'administration.
- Microservices.
- Dashboard métier.
- API REST protégée avec rôles.

Dans une application réelle :

- les mots de passe doivent être hachés avec Argon2 ou bcrypt ;
- le secret JWT doit être stocké dans une variable d'environnement ou un gestionnaire de secrets ;
- les communications doivent utiliser HTTPS ;
- les tokens doivent avoir une durée de vie adaptée ;
- un mécanisme de révocation ou de renouvellement peut être nécessaire ;
- les règles d'autorisation doivent être vérifiées côté serveur.

## 17. Livrables

- `server.py` et `client.py`.
- Capture du login réussi.
- Capture de `/profile` avec un JWT valide.
- Capture de `/reports` avec Alice puis Bob.
- Capture d'un JWT expiré.
- Capture ou preuve du rejet d'un JWT modifié.
- Réponses aux questions finales.
- Synthèse de 8 à 10 lignes sur JWT, HS256, authentification et autorisation.

## 18. Synthèse

JWT est un format de jeton utilisé pour transmettre les informations d'identité et d'autorisation entre un client et une API. Un JWT possède trois parties : le header, le payload et la signature. HS256 signifie HMAC-SHA256 : le serveur utilise un secret partagé pour signer le token. Le payload contient des claims comme `sub`, `role`, `iat` et `exp`. Le payload est encodé en Base64URL et n'est donc pas chiffré : il peut être lu. La signature garantit que le header et le payload n'ont pas été modifiés. Lors du login, l'utilisateur envoie ses identifiants une seule fois et reçoit un token. Pour chaque requête protégée, il envoie ce token dans le header `Authorization: Bearer <token>`. L'authentification vérifie l'identité de l'utilisateur, tandis que l'autorisation vérifie ses permissions. Le claim `exp` limite la durée de validité du token. Un code 401 indique un problème d'authentification ou un jeton invalide, alors qu'un code 403 indique un utilisateur authentifié mais non autorisé. Même avec JWT, HTTPS reste nécessaire pour protéger les échanges. Enfin, le secret doit rester confidentiel et les mots de passe doivent être hachés avec une technologie robuste comme Argon2 ou bcrypt.
