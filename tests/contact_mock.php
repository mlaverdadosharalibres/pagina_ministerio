<?php
// Solo para tests con PHP -d disable_functions=mail. Nunca se copia a dist/.
function mail($to, $subject, $body, $headers): bool {
    return ($_SERVER['HTTP_X_TEST_TRANSPORT'] ?? '') !== 'fail';
}
