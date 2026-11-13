<?php
namespace App\Services\Web;
use Illuminate\Http\Request;
final class DataReauthentication {
 public function start(Request $request):void {
  $request->session()->forget('data_rights');
  $request->session()->put('data_rights.intent',['user_id'=>$request->user()->id,'started_at'=>now()->timestamp]);
 }
 public function pending(Request $request):bool {return $request->session()->has('data_rights.intent');}
 public function bindState(Request $request):void {
  if($this->pending($request))$request->session()->put('data_rights.intent.state_hash',hash('sha256',(string)$request->session()->get('state')));
 }
 public function cancel(Request $request):void {$request->session()->forget('data_rights');}
 public function finish(Request $request,mixed $socialUser,string $provider):bool {
  $intent=$request->session()->get('data_rights.intent',[]);$user=$request->user();
  $this->cancel($request);
  $state=$request->query('state');
  if(!$user || $user->is_suspended || $user->trashed() || $provider!=='google' || $user->provider!=='google'
   || !$user->email_verified_at || !$user->provider_id || ($intent['user_id']??null)!==$user->id
   || !is_int($intent['started_at']??null) || now()->timestamp-($intent['started_at'])<0 || now()->timestamp-($intent['started_at'])>=300
   || !is_string($state) || $state==='' || !isset($intent['state_hash']) || !hash_equals($intent['state_hash'],hash('sha256',$state))
   || (string)$socialUser->getId()!==(string)$user->provider_id
   || strcasecmp((string)$socialUser->getEmail(),$user->email)!==0
   || ($socialUser->user['email_verified']??$socialUser->user['verified_email']??false)!==true) return false;
  $request->session()->regenerate(true);
  $request->session()->put('data_rights.confirmed',['user_id'=>$user->id,'at'=>now()->timestamp]);
  return true;
 }
 public function recent(Request $request):bool {
  $grant=$request->session()->get('data_rights.confirmed',[]);$user=$request->user();
  return $user && !$user->is_suspended && $user->provider==='google' && $user->email_verified_at && $user->provider_id
   && ($grant['user_id']??null)===$user->id && is_int($grant['at']??null)
   && now()->timestamp-$grant['at']>=0 && now()->timestamp-$grant['at']<300;
 }
}
