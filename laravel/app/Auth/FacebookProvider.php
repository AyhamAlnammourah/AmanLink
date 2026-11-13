<?php
namespace App\Auth;
final class FacebookProvider extends \Laravel\Socialite\Two\FacebookProvider {
 protected function getHttpClient(){ $client=parent::getHttpClient();PublicOAuthTransport::guard($client);return $client; }
}
