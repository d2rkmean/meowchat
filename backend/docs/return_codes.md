
* 400:USERNAME_EXISTS — пользователь с таким username уже зарегистрирован
* 500:INTERNAL_SERVER_ERROR — внутренняя ошибка сервера при сохранении пользователя


* 401:INVALID_CREDENTIALS — неверный username или пароль


* 401:INVALID_TOKEN — токен отсутствует, повреждён или невалиден
* 401:TOKEN_EXPIRED — срок действия токена истёк
* 401:USER_NOT_FOUND — пользователь из токена не найден в БД

---


* 401:INVALID_TOKEN — невалидный токен
* 401:TOKEN_EXPIRED — токен истёк
* 401:USER_NOT_FOUND — пользователь не найден


* 401:INVALID_TOKEN — невалидный токен
* 401:TOKEN_EXPIRED — токен истёк
* 404:USER_NOT_FOUND — пользователь с указанным username не найден


* 400:NO_FIELDS_TO_UPDATE — не передано ни одного поля для обновления
* 401:INVALID_TOKEN — невалидный токен
* 401:TOKEN_EXPIRED — токен истёк

---


* 401:INVALID_TOKEN — невалидный токен
* 401:TOKEN_EXPIRED — токен истёк
* 404:USER_NOT_FOUND — пользователь с указанным username не найден


* 400:CANNOT_CHAT_WITH_YOURSELF — нельзя создать чат с самим собой
* 401:INVALID_TOKEN — невалидный токен
* 401:TOKEN_EXPIRED — токен истёк
* 404:USER_NOT_FOUND — получатель не найден


* 400:INVALID_CHAT_ID — невалидный формат chat_id
* 401:INVALID_TOKEN — невалидный токен
* 401:TOKEN_EXPIRED — токен истёк
* 403:NOT_A_PARTICIPANT — текущий пользователь не является участником чата
* 404:CHAT_NOT_FOUND — чат не найден


* 400:INVALID_CHAT_ID — невалидный формат chat_id
* 401:INVALID_TOKEN — невалидный токен
* 401:TOKEN_EXPIRED — токен истёк
* 403:NOT_A_PARTICIPANT — текущий пользователь не является участником чата
* 404:CHAT_NOT_FOUND — чат не найден


* 400:INVALID_CHAT_ID — невалидный формат chat_id
* 401:INVALID_TOKEN — невалидный токен
* 401:TOKEN_EXPIRED — токен истёк
* 403:NOT_A_PARTICIPANT — текущий пользователь не является участником чата
* 404:CHAT_NOT_FOUND — чат не найден


* 401:INVALID_TOKEN — невалидный токен
* 401:TOKEN_EXPIRED — токен истёк
* 404:FILE_NOT_FOUND — файл с указанным именем не найден


* 400:INVALID_CHAT_ID — невалидный формат chat_id
* 401:INVALID_TOKEN — невалидный токен
* 401:TOKEN_EXPIRED — токен истёк
* 403:NOT_A_PARTICIPANT — текущий пользователь не является участником чата
* 404:CHAT_NOT_FOUND — чат не найден


* 400:INVALID_MESSAGE_ID — невалидный формат message_id
* 401:INVALID_TOKEN — невалидный токен
* 401:TOKEN_EXPIRED — токен истёк
* 403:NOT_YOUR_MESSAGE — сообщение принадлежит другому пользователю
* 404:MESSAGE_NOT_FOUND — сообщение не найдено

---


* 401:INVALID_TOKEN — невалидный токен
* 401:TOKEN_EXPIRED — токен истёк


* 400:INVALID_POST_ID — невалидный формат post_id
* 401:INVALID_TOKEN — невалидный токен
* 401:TOKEN_EXPIRED — токен истёк
* 403:NOT_YOUR_POST — пост принадлежит другому пользователю
* 404:POST_NOT_FOUND — пост не найден


* 401:INVALID_TOKEN — невалидный токен
* 401:TOKEN_EXPIRED — токен истёк


* 400:INVALID_POST_ID — невалидный формат post_id
* 401:INVALID_TOKEN — невалидный токен
* 401:TOKEN_EXPIRED — токен истёк
* 404:POST_NOT_FOUND — пост не найден


* 400:INVALID_POST_ID — невалидный формат post_id
* 401:INVALID_TOKEN — невалидный токен
* 401:TOKEN_EXPIRED — токен истёк
* 404:POST_NOT_FOUND — пост не найден


* 400:INVALID_COMMENT_ID — невалидный формат comment_id
* 401:INVALID_TOKEN — невалидный токен
* 401:TOKEN_EXPIRED — токен истёк
* 403:NOT_YOUR_COMMENT — комментарий принадлежит другому пользователю
* 404:COMMENT_NOT_FOUND — комментарий не найден

---


* 4001 (WebSocket close) — невалидный или отсутствующий токен