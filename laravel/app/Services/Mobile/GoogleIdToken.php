<?php
namespace App\Services\Mobile;

use App\Services\PublicDestination;
use Firebase\JWT\{JWT,JWK};
use Illuminate\Support\Facades\{Cache,Http};

final class GoogleIdToken {
    private const CERTS='https://www.googleapis.com/oauth2/v3/certs';

    public function verify(string $token,string $platform):array {
        $audience=config("mobile.google.$platform.audience");
        if(!is_string($audience)||trim($audience)==='')throw new ApiProblem('auth_unavailable',503);
        try {
            $parts=explode('.',$token);if(count($parts)!==3)throw new \RuntimeException;
            $header=JWT::jsonDecode(JWT::urlsafeB64Decode($parts[0]));
            if(($header->alg??null)!=='RS256'||!is_string($header->kid??null)||strlen($header->kid)>128)throw new \RuntimeException;
        }catch(\Throwable){throw new ApiProblem('invalid_identity',401);}
        $keys=Cache::get('mobile.google.public-jwks');
        if(!is_array($keys)||!collect($keys['keys']??[])->contains('kid',$header->kid)){
            if(!Cache::add('mobile.google.key-refresh',true,30))throw new ApiProblem('auth_unavailable',503);
            try {
                $options=app(PublicDestination::class)->options(self::CERTS);
                $response=Http::withOptions($options)->acceptJson()->connectTimeout(3)->timeout(5)->get(self::CERTS);
                if(!$response->successful()||strlen($response->body())>65536)throw new \RuntimeException;
                $keys=$response->json();
                if(!is_array($keys['keys']??null)||count($keys['keys'])>20||!count($keys['keys']))throw new \RuntimeException;
                foreach($keys['keys'] as $key)if(($key['kty']??null)!=='RSA'||($key['alg']??'RS256')!=='RS256'||($key['use']??'sig')!=='sig')throw new \RuntimeException;
                preg_match('/max-age=(\d+)/i',$response->header('Cache-Control',''),$match);
                Cache::put('mobile.google.public-jwks',$keys,min(3600,max(1,(int)($match[1]??300))));
            }catch(\Throwable){throw new ApiProblem('auth_unavailable',503);}
        }
        try {
            $p=(array)JWT::decode($token,JWK::parseKeySet($keys,'RS256'));
            $presenter=config("mobile.google.$platform.presenter")?:$audience;
            if(!in_array($p['iss']??null,['accounts.google.com','https://accounts.google.com'],true)
                ||($p['aud']??null)!==$audience || (isset($p['azp'])&&$p['azp']!==$presenter)
                ||!is_int($p['exp']??null)||$p['exp']<=time()||!is_int($p['iat']??null)||$p['iat']>time()+30||$p['iat']>$p['exp']
                ||($p['email_verified']??null)!==true || !is_string($p['sub']??null)||!preg_match('/^[A-Za-z0-9_-]{1,255}$/D',$p['sub'])
                ||!is_string($p['email']??null)||strlen($p['email'])>254||!filter_var($p['email'],FILTER_VALIDATE_EMAIL))throw new \RuntimeException;
            return ['sub'=>$p['sub'],'email'=>strtolower($p['email']),'name'=>is_string($p['name']??null)?mb_substr($p['name'],0,200):null,
                'picture'=>is_string($p['picture']??null)&&strlen($p['picture'])<=2048?$p['picture']:null];
        }catch(\Throwable){throw new ApiProblem('invalid_identity',401);}
    }
}
