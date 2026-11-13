<?php

namespace App\Services;

class OutputSafety
{
    public static function defang(string $text): string
    {
        return preg_replace_callback('~https?://[^\s<>"\']+|\b(?:[a-z0-9-]+\.)+[a-z]{2,63}(?:/[^\s<>"\']*)?~iu',
            fn ($match) => str_ireplace(['https://', 'http://', '.'], ['hxxps://', 'hxxp://', '[.]'], $match[0]), $text);
    }
}
