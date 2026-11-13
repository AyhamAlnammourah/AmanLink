<?php

namespace App\Auth;

use GuzzleHttp\Exception\ConnectException;
use GuzzleHttp\HandlerStack;
use GuzzleHttp\Middleware;
use Laravel\Socialite\Two\GoogleProvider as SocialiteGoogleProvider;

class GoogleProvider extends SocialiteGoogleProvider
{
    private bool $readRetryInstalled = false;

    protected function getTokenUrl()
    {
        return 'https://oauth2.googleapis.com/token';
    }

    protected function getUserByToken($token)
    {
        if ($this->isJwtToken($token)) {
            return parent::getUserByToken($token);
        }
        $response = $this->getHttpClient()->get('https://openidconnect.googleapis.com/v1/userinfo', [
            'headers' => ['Accept' => 'application/json', 'Authorization' => 'Bearer ' . $token],
        ]);
        return json_decode((string) $response->getBody(), true, 512, JSON_THROW_ON_ERROR);
    }

    protected function getHttpClient()
    {
        $client = parent::getHttpClient();
        PublicOAuthTransport::guard($client);
        if (!$this->readRetryInstalled) {
            $handler = $client->getConfig('handler');
            if ($handler instanceof HandlerStack) {
                $handler->push(Middleware::retry(
                    static function ($retries, $request, $response = null, $exception = null) {
                        // Authorization codes are single use: never replay token POSTs.
                        return $retries < 1 && $request->getMethod() === 'GET'
                            && in_array($request->getUri()->getHost(), ['openidconnect.googleapis.com', 'www.googleapis.com'], true)
                            && (($response && in_array($response->getStatusCode(), [500, 502, 503, 504], true)) || $exception instanceof ConnectException);
                    },
                    static fn () => 200,
                ), 'google_safe_read_retry');
            }
            $this->readRetryInstalled = true;
        }
        return $client;
    }
}
