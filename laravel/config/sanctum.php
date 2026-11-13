<?php
return [
    'stateful'=>[],
    'guard'=>[], // This API accepts bearer tokens only, never a web session.
    'expiration'=>60*24*30,
    'token_prefix'=>'',
    'middleware'=>[],
];
