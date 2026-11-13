<?php
namespace App\Services\Web;
use App\Models\{ConsentLog,LegalRequest,ScanCase,ScanResult,ScanFeedback,User,MobileDevice,MobileReport};
use App\Services\TechnicalResponse;
final class AccountDataExport {
 public function profile(User $u):array {
  $photo=$u->google_avatar_url;
  if($photo)$photo=preg_split('/[?#]/',$photo,2)[0];
  return TechnicalResponse::redact(['id'=>$u->id,'name'=>$u->name,'email'=>$u->email,'photo_url'=>$photo,
   'created_at'=>$this->time($u->created_at),'experience_level'=>$u->experience_level,'credits'=>$u->scan_credits,
   'updated_at'=>$this->time($u->updated_at),'email_verified_at'=>$this->time($u->email_verified_at),
   'font_scale'=>$u->font_scale,'simple_mode'=>$u->simple_mode,'auto_read'=>$u->auto_read,'caregiver_complete'=>$u->caregiver_complete,
   'daily_scan_limit'=>$u->daily_scan_limit,'legal_version'=>$u->legal_version,'legal_accepted_at'=>$this->time($u->legal_accepted_at)]);
 }
 private function time($date):?string {return $date?->copy()->timezone('Asia/Amman')->toIso8601String();}
 public function rows(User $user,string $section):iterable {
  if($section==='profile'){yield $this->profile($user);return;}
  $query=match($section){
   'history'=>ScanResult::where('user_id',$user->id)->select(['id','scan_type','threat_level','created_at']),
   'cases'=>ScanCase::where('user_id',$user->id)->select(['id','scan_type','threat_level','created_at','updated_at']),
   'consents'=>ConsentLog::where('user_id',$user->id)->select(['id','consent_type','policy_version','granted','recorded_at']),
   'privacy_requests'=>LegalRequest::where('user_id',$user->id)->select(['id','kind','category','status','created_at','due_at','closed_at']),
   'feedback'=>ScanFeedback::where('user_id',$user->id)->select(['id','scan_type','predicted','availability','assessment','expected','language','policy_version','has_raw','kind','review_status','created_at','raw_expires_at']),
   'mobile_tokens'=>$user->tokens()->select(['id','name','created_at','last_used_at','expires_at']),
   'mobile_devices'=>MobileDevice::where('user_id',$user->id)->select(['id','platform','provider','created_at','updated_at']),
   'mobile_reports'=>MobileReport::where('user_id',$user->id)->select(['id','scan_result_id','category','expected_verdict','status','created_at']),
  };
  foreach($query->orderBy('id')->lazyById(500) as $record){
   // Explicit scalar projection; never serialize model attributes, evidence or decrypted snapshots.
   $row=['id'=>$record->id];
   foreach(match($section){'history'=>['scan_type','threat_level','created_at'],'cases'=>['scan_type','threat_level','created_at','updated_at'],
    'consents'=>['consent_type','policy_version','granted','recorded_at'],'privacy_requests'=>['kind','category','status','created_at','due_at','closed_at'],
    'feedback'=>['scan_type','predicted','availability','assessment','expected','language','policy_version','has_raw','kind','review_status','created_at','raw_expires_at'],
    'mobile_tokens'=>['name','created_at','last_used_at','expires_at'],'mobile_devices'=>['platform','provider','created_at','updated_at'],
    'mobile_reports'=>['scan_result_id','category','expected_verdict','status','created_at']} as $field){
    $value=$record->$field;
    $row[$field]=$value instanceof \DateTimeInterface ? $this->time($value) : $value;
   }
   yield TechnicalResponse::redact($row);
  }
 }
 public function download(User $user,string $format){
  $sections=['profile','history','cases','consents','privacy_requests','feedback','mobile_tokens','mobile_devices','mobile_reports'];
  return response()->streamDownload(function()use($user,$format,$sections){
   if($format==='json'){
    echo '{"format":"amanlink-account-v1","timezone":"Asia/Amman","exported_at":'.json_encode(now('Asia/Amman')->toIso8601String());
    foreach($sections as $section){echo ','.json_encode($section).':[';$first=true;foreach($this->rows($user,$section) as $row){if(!$first)echo ',';echo json_encode($row,JSON_UNESCAPED_UNICODE|JSON_INVALID_UTF8_SUBSTITUTE|JSON_THROW_ON_ERROR);$first=false;}echo ']';}echo '}';
   }else{
    $out=fopen('php://output','w');fwrite($out,"\xEF\xBB\xBF");fputcsv($out,__('rights.csv_headers'),',','"','');
    foreach($sections as $section)foreach($this->rows($user,$section) as $row)foreach($row as $field=>$value){
     $cells=[$section,(string)$row['id'],$field,is_bool($value)?($value?'true':'false'):(string)$value];
     $cells=array_map(fn($s)=>preg_match('/^[\s\x{FEFF}]*[=+@\-\t\r\n]/u',$s)?"'".$s:$s,$cells);
     fputcsv($out,$cells,',','"','');
    }fclose($out);
   }
  },'amanlink-my-data.'.$format,['Content-Type'=>$format==='json'?'application/json; charset=UTF-8':'text/csv; charset=UTF-8',
   'Cache-Control'=>'no-store, private','X-Content-Type-Options'=>'nosniff','Referrer-Policy'=>'no-referrer']);
 }
}
