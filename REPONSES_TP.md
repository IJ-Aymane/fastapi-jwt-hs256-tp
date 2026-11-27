# Réponses au TP

## 1. Que signifie HS256 ? Le contenu du JWT est-il chiffré ?

HS256 signifie HMAC-SHA256 : le même secret sert à signer et à vérifier le JWT. Le payload est encodé en Base64URL, donc lisible et non chiffré.

## 2. Pourquoi le mot de passe n'est-il pas renvoyé à chaque requête ? Que contiennent sub et role ?

Le mot de passe n'est pas envoyé après la connexion pour limiter son exposition. `sub` identifie l'utilisateur (`alice` ou `bob`) et `role` indique ses droits (`analyst` ou `viewer`).

## 3. Différence entre HTTP 401 et 403 dans ce TP ?

401 signifie que l'authentification est absente ou invalide. 403 signifie que l'identité est connue, mais que l'utilisateur n'a pas l'autorisation demandée.

## 4. Pourquoi un JWT doit-il avoir une durée de vie limitée ?

La durée limitée réduit les dommages si un token est volé. Le claim `exp` indique quand le serveur doit refuser le jeton.

## 5. Pourquoi peut-on lire le payload sans la clé ? Pourquoi ne peut-on pas modifier role sans invalider la signature ? Que se passe-t-il si SECRET est volé ?

Le payload est seulement encodé en Base64URL. Modifier `role` change les données signées : la nouvelle signature ne correspond plus à celle produite avec `SECRET`. Si le secret est volé, un attaquant peut signer de faux tokens valides.

## 6. Questions finales

- **Structure d'un JWT :** header, payload et signature, séparés par des points.
- **Signature vs chiffrement :** la signature vérifie l'intégrité et l'origine ; le chiffrement protège la confidentialité. HS256 signe mais ne chiffre pas.
- **Rôle du secret :** il sert à calculer et vérifier la signature HMAC-SHA256.
- **Rôle de exp et sub :** `exp` limite la durée de validité ; `sub` contient l'identité de l'utilisateur.
- **Pourquoi Bob n'a pas accès à `/reports` :** son claim `role` vaut `viewer`, alors que l'API accepte seulement `analyst` ou `admin`.
- **Authentification vs autorisation :** l'authentification vérifie l'identité ou la validité du token ; l'autorisation vérifie les droits d'accès.

## 10. Pourquoi HTTPS reste-t-il nécessaire même avec JWT ?

HTTPS chiffre le canal de communication : il empêche l'interception du mot de passe lors du login, du token lors de son transport et des données sensibles renvoyées par l'API. HS256 protège l'intégrité du JWT, mais pas sa confidentialité sur le réseau.

## Synthèse

Un JWT est composé d'un header, d'un payload et d'une signature séparés par des points. HS256 utilise HMAC-SHA256 et un secret partagé pour signer le token. Le payload est lisible sans le secret, mais sa modification invalide la signature. Après `/login`, le client envoie le JWT dans `Authorization: Bearer <token>`. L'API vérifie d'abord sa signature et sa date d'expiration. Elle extrait ensuite les claims `sub` et `role`. La route `/profile` exige seulement un token valide, tandis que `/reports` exige un rôle `analyst` ou `admin`. HTTP 401 indique une authentification absente ou invalide ; HTTP 403 indique une autorisation refusée. Cette séparation rend les API stateless, sans session serveur. Néanmoins, HTTPS reste obligatoire pour protéger les identifiants et les tokens sur le réseau.
