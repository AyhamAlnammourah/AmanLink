<?php
namespace App\Services;
use App\Models\{ScanFeedback,User};
use App\Services\Web\ConsentLedger;
use Illuminate\Support\Facades\{Crypt,DB};
use Illuminate\Support\Str;
use Illuminate\Validation\ValidationException;
final class ScanFeedbackService {
 public function capture(array $result,User $actor,array $raw=[]):string {
  $d=$result['details'];$status='ok';
  foreach([$d['analysis_status']??null,$d['lookup_status']??null,$d['inspection_status']??null,$d['email_metadata']['analysis_status']??null] as $s)if(in_array($s,['inconclusive','unavailable','partial','consent_required'],true))$status='unavailable';
  if(($d['verdict_available']??true)===false)$status='unavailable';
  $type=$result['scan_type'];$candidate=[];
  if(!in_array($type,['sms','message','link','qr','file','email','domain','breach'],true))throw new \RuntimeException('Unsupported feedback type');
  if(in_array($type,['sms','message'],true)&&is_string($raw['text']??null))$candidate=['text'=>mb_substr($raw['text'],0,10000),'url'=>''];
  if($type==='link'&&is_string($raw['url']??null))$candidate=['text'=>'','url'=>mb_substr($raw['url'],0,2000)];
  $language=$this->language($candidate['text']??'');
  $fingerprint=$result['analysis']['rules_sha256']??null;if(!is_string($fingerprint)||!preg_match('/^[a-f0-9]{64}$/D',$fingerprint))$fingerprint=null;
  return Crypt::encryptString(json_encode(['user_id'=>$actor->id,'policy_version'=>config('legal.version'),'capture_id'=>(string)Str::uuid(),'expires_at'=>now()->addMinutes(30)->timestamp,'scan_type'=>$type,
   'predicted'=>$status==='ok'?$result['threat_level']:null,'availability'=>$status,'language'=>$language,'rules_sha256'=>$fingerprint,'candidate'=>$candidate],JSON_THROW_ON_ERROR));
 }
 private function language(string $text):string {
  $text=preg_replace('~https?://\S+~iu',' ',$text);$ar=preg_match('/[\x{0621}-\x{064a}]/u',$text);$en=preg_match('/[A-Za-z]/',$text);
  return $ar&&$en?'mixed':($ar?'ar':($en?'en':'und'));
 }
 public function submit(User $user,array $v):ScanFeedback {
  if($user->is_suspended||$user->trashed())throw new \Illuminate\Auth\Access\AuthorizationException;
  try{$capture=json_decode(Crypt::decryptString($v['feedback_payload']),true,32,JSON_THROW_ON_ERROR);
   if(($capture['user_id']??null)!==$user->id||($capture['policy_version']??null)!==config('legal.version')||($capture['expires_at']??0)<=now()->timestamp||!Str::isUuid($capture['capture_id']??''))throw new \RuntimeException();
  }catch(\Throwable){throw ValidationException::withMessages(['feedback'=>__('eval_lab.expired')]);}
  $raw=(bool)($v['store_raw']??false);$expected=$v['assessment']==='correct'?$capture['predicted']:($v['assessment']==='incorrect'?($v['expected']??null):null);
  if($raw&&(!$capture['candidate']||!in_array($v['kind']??null,EvaluationLab::KINDS,true)||!($v['content_permission']??false)))throw ValidationException::withMessages(['feedback'=>__('eval_lab.raw_invalid')]);
  if($raw&&TechnicalResponse::redact($capture['candidate'])!==$capture['candidate'])throw ValidationException::withMessages(['feedback'=>__('eval_lab.raw_invalid')]);
  return DB::transaction(function()use($capture,$raw,$v,$user,$expected){
   User::whereKey($user->id)->lockForUpdate()->firstOrFail();
   $existing=ScanFeedback::where('capture_id',$capture['capture_id'])->first();if($existing)return $existing;
   if(ScanFeedback::where('user_id',$user->id)->count()>=100)throw ValidationException::withMessages(['feedback'=>__('eval_lab.feedback_full')]);
   $row=ScanFeedback::create(['user_id'=>$user->id,'capture_id'=>$capture['capture_id'],'scan_type'=>$capture['scan_type'],'predicted'=>$capture['predicted'],'availability'=>$capture['availability'],'assessment'=>$v['assessment'],
    'expected'=>$expected,'language'=>$capture['language'],'rules_sha256'=>$capture['rules_sha256'],'policy_version'=>config('legal.version'),
    'has_raw'=>$raw,'raw_sample'=>$raw?$capture['candidate']:null,'raw_expires_at'=>$raw?now('Asia/Amman')->addDays(30)->utc():null,'kind'=>$raw?$v['kind']:null]);
   $ledger=app(ConsentLedger::class);$ledger->record($user,'feedback.metadata',true);if($raw)$ledger->record($user,'feedback.sample',true);return $row;
  });
 }
 public function withdraw(User $user,int $id):void {
  DB::transaction(function()use($user,$id){$row=ScanFeedback::where('user_id',$user->id)->lockForUpdate()->findOrFail($id);$ledger=app(ConsentLedger::class);
   $ledger->record($user,'feedback.metadata',false,$row->policy_version);if($row->has_raw)$ledger->record($user,'feedback.sample',false,$row->policy_version);$row->delete();});
 }
 public function prune():int {
  return ScanFeedback::where('raw_expires_at','<=',now())->where('has_raw',true)->update(['raw_sample'=>null,'has_raw'=>false,'review_status'=>'expired']);
 }
 public function review(ScanFeedback $row,User $admin,array $v):void {
  if($v['status']==='approved'&&(!$row->has_raw||!$row->raw_expires_at?->isFuture()))throw ValidationException::withMessages(['feedback'=>__('eval_lab.expired')]);
  $data=['review_status'=>$v['status'],'review_label'=>$v['status']==='approved'?$v['label']:null,'reviewed_by'=>$admin->id,'reviewed_at'=>now()];
  if($v['status']==='approved')$data['kind']=$v['kind'];
  if($v['status']==='excluded')$data+=['raw_sample'=>null,'has_raw'=>false];$row->update($data);
 }
 public function export(){
  $this->prune();return response()->streamDownload(function(){
   $out=fopen('php://output','w');fwrite($out,"\xEF\xBB\xBF");fputcsv($out,['text','url','label','source','kind'],',','"','');
   foreach(ScanFeedback::where('review_status','approved')->where('has_raw',true)->where('raw_expires_at','>',now())->orderBy('id')->lazyById(100) as $r){
    $raw=$r->raw_sample;$cells=[$raw['text']??'',$raw['url']??'',$r->review_label,'consented_reviewed_feedback',$r->kind];
    // Reject formula-leading fields rather than changing the text that will be evaluated.
    if(array_filter($cells,fn($s)=>preg_match('/^[\s\x{FEFF}]*[=+@\-\t\r\n]/u',$s)))continue;
    fputcsv($out,$cells,',','"','');
   }fclose($out);
  },'amanlink-consented-reviewed-feedback.csv',['Content-Type'=>'text/csv; charset=UTF-8','Cache-Control'=>'no-store, private','Referrer-Policy'=>'no-referrer','X-Content-Type-Options'=>'nosniff']);
 }
}
