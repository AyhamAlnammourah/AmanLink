<?php
namespace App\Services;
use Illuminate\Http\Client\ConnectionException;
final class EngineDiagnostics {
 public function inspect():array {
  $configured=!in_array((string)config('services.engine_secret'),['','changeme-amanlink-secret'],true);
  if(!$configured)return ['state'=>'not_configured','connected'=>false,'providers'=>[]];
  try {
   $client=app(EngineClient::class);$r=$client->request()->timeout(5)->get($client->url('internal/status'));
   if(in_array($r->status(),[401,403],true))return ['state'=>'refused','connected'=>false,'providers'=>[]];
   $data=$r->json();if(!$r->successful()||!is_array($data)||!is_array($data['providers']??null))return ['state'=>'bad_response','connected'=>false,'providers'=>[]];
   $providers=[];foreach(config('amanlink.providers') as $item){$key=$item['setting'];$providers[$key]=($data['providers'][$key]??false)===true;}
   return ['state'=>'connected','connected'=>true,'providers'=>$providers];
  }catch(ConnectionException){return ['state'=>'offline','connected'=>false,'providers'=>[]];}
   catch(\Throwable){return ['state'=>'unavailable','connected'=>false,'providers'=>[]];}
 }
}
