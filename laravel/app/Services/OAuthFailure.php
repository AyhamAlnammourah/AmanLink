<?php

namespace App\Services;

use GuzzleHttp\Exception\RequestException;

class OAuthFailure
{
    public static function describe(\Throwable $error): array
    {
        $details = ['exception' => get_class($error), 'phase' => 'account_setup'];
        $category = 'account_setup';
        if (method_exists($error, 'getRequest')) {
            $uri = $error->getRequest()->getUri();
            $path = $uri->getPath();
            $details['phase'] = str_contains($path, 'token') ? 'token_exchange' : (str_contains($path, 'userinfo') ? 'profile' : 'provider_request');
            $details['host'] = in_array($uri->getHost(), ['www.googleapis.com', 'oauth2.googleapis.com', 'openidconnect.googleapis.com'], true) ? $uri->getHost() : 'other';
            $category = 'connection';
        }
        if ($error instanceof RequestException && $error->hasResponse()) {
            $response = $error->getResponse();
            $details['http_status'] = $response->getStatusCode();
            $category = $response->getStatusCode() >= 500 ? 'provider_unavailable' : 'provider_rejected';
            $body = (string) $response->getBody();
            $data = strlen($body) <= 8192 ? json_decode($body, true) : null;
            $code = is_array($data) ? ($data['error'] ?? null) : null;
            if (is_string($code) && in_array($code, ['invalid_grant', 'invalid_client', 'invalid_request', 'access_denied', 'redirect_uri_mismatch'], true)) {
                $details['provider_error'] = $code;
                $category = $code;
            }
        }
        if (method_exists($error, 'getHandlerContext')) {
            $context = $error->getHandlerContext();
            if (isset($context['errno'])) $details['curl_errno'] = (int) $context['errno'];
        }
        $details['category'] = $category;
        $message = match ($category) {
            'provider_unavailable' => 'Google sign-in is temporarily unavailable. Please start a new sign-in attempt.',
            'invalid_grant' => 'This Google sign-in attempt expired or was already used. Please start again from the sign-in button.',
            'invalid_client', 'redirect_uri_mismatch' => 'Google rejected the application configuration. Please check the OAuth client settings.',
            'connection' => 'The server could not reach Google securely. Please try signing in again in a moment.',
            'provider_rejected', 'invalid_request', 'access_denied' => 'Google could not authorize this sign-in request. Please start again from the sign-in button.',
            default => 'Your account could not be set up. Please try again using a new sign-in attempt.',
        };
        return ['context' => $details, 'message' => $message];
    }
}
