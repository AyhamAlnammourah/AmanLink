<?php
namespace App\Services\Web;
use App\Models\{ConsentLog,User};
use Illuminate\Support\Facades\DB;
final class ConsentLedger {
 public function record(User $user,string $type,bool $granted,?string $version=null):void {
  ConsentLog::create(['user_id'=>$user->id,'consent_type'=>$type,'policy_version'=>$version??config('legal.version'),
   'granted'=>$granted,'recorded_at'=>now()->utc()]);
 }
 public function providers(?User $actor,string $scan,bool $consent):void {
  if(!$consent || !$actor) return;
  $types=match($scan){
   'link','qr'=>['provider.safe_browsing.'.$scan,'provider.virustotal.'.$scan],
   'file'=>['provider.virustotal.file_hash'],
   'sms','message'=>['provider.gemini.'.$scan],
   'breach'=>['provider.hibp.email'],
   'email'=>['lookup.dns.email'],default=>[]
  };
  DB::transaction(function()use($types,$actor){foreach($types as $type)$this->record($actor,$type,true);});
 }
}
