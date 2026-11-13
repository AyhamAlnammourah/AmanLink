<?php
namespace App\Services;
use App\Models\{EvaluationRun,User};
use Illuminate\Http\UploadedFile;
use Illuminate\Validation\ValidationException;
final class EvaluationLab {
 const VERDICTS=['potential_threat','use_caution','no_warning'];
 const SCANNERS=['sms','link','message'];const LANGUAGES=['ar','en','mixed','und'];const KINDS=['synthetic','real'];
 public function parse(UploadedFile $file):array {
  $bad=fn()=>ValidationException::withMessages(['dataset'=>__('eval_lab.invalid')]);
  if(!$file->getSize() || $file->getSize()>1024*1024 || !mb_check_encoding(file_get_contents($file->getRealPath()),'UTF-8'))throw $bad();
  $stream=fopen($file->getRealPath(),'rb');$rows=[];$seen=[];
  try{
   $header=fgetcsv($stream,0,',','"','');if(is_array($header))$header[0]=preg_replace('/^\xEF\xBB\xBF/','',$header[0]);
   if($header!==['text','url','label','source','kind'])throw $bad();
   while(($values=fgetcsv($stream,0,',','"',''))!==false){
    if($values===[null])continue;if(count($values)!==5 || count($rows)>=500)throw $bad();
    $row=array_combine($header,array_map(fn($v)=>(string)$v,$values));
    if((!trim($row['text']) && !trim($row['url'])) || mb_strlen($row['text'])>10000 || mb_strlen($row['url'])>2000 || !trim($row['source']) || mb_strlen($row['source'])>200 || !in_array($row['label'],self::VERDICTS,true) || !in_array($row['kind'],self::KINDS,true) || str_contains(implode('',$row),"\0"))throw $bad();
    $key=json_encode(array_map(fn($v)=>mb_strtolower(preg_replace('/\s+/u',' ',trim($v))),[$row['text'],$row['url']]));
    if(isset($seen[$key]))throw $bad();$seen[$key]=true;$rows[]=$row;
   }
  }finally{fclose($stream);}
  if(count($rows)<2)throw $bad();return $rows;
 }
 public function run(UploadedFile $file,User $actor):EvaluationRun {
  $samples=$this->parse($file);
  if(EvaluationRun::count()>=100)throw ValidationException::withMessages(['dataset'=>__('eval_lab.full')]);
  $engine=app(EngineClient::class);$response=$engine->request()->timeout(120)->post($engine->url('internal/evaluate-v2'),['samples'=>$samples]);
  if(!$response->successful())throw new \RuntimeException('Evaluation unavailable');
  $report=$this->project($response->json());
  return EvaluationRun::create(['user_id'=>$actor->id,'name'=>__('eval_lab.title').' · '.now('Asia/Amman')->format('Y-m-d H:i'),'report'=>$report]);
 }
 public function project(mixed $data):array {
  $bad=fn()=>new \RuntimeException('Invalid metadata-only evaluation report');
  if(!is_array($data) || ($data['format']??'')!=='amanlink-evaluation-v2')throw $bad();
  $out=['format'=>'amanlink-evaluation-v2','external_apis_used'=>[]];
  foreach(['sample_count','source_count'] as $key){$v=$data[$key]??null;if(!is_int($v)||$v<1||$v>500)throw $bad();$out[$key]=$v;}
  foreach(['dataset_sha256','rules_sha256'] as $key){$v=$data[$key]??null;if(!is_string($v)||!preg_match('/^[a-f0-9]{64}$/D',$v))throw $bad();$out[$key]=$v;}
  foreach(self::KINDS as $kind)foreach(self::SCANNERS as $scanner)foreach(self::LANGUAGES as $lang){
   $g=$data['groups'][$kind][$scanner][$lang]??[];$safe=[];
   foreach(['count','scored','unavailable','not_applicable'] as $key){$v=$g[$key]??null;if(!is_int($v)||$v<0||$v>500)throw $bad();$safe[$key]=$v;}
   foreach(self::VERDICTS as $verdict)foreach(['support','tp','fp','fn','tn','precision','recall','f1','false_positive_rate'] as $key){
    if(!array_key_exists($key,$g['verdicts'][$verdict]??[]))throw $bad();$v=$g['verdicts'][$verdict][$key];
    if(in_array($key,['support','tp','fp','fn','tn'])){if(!is_int($v)||$v<0||$v>500)throw $bad();}
    elseif($v!==null && ((!is_float($v)&&!is_int($v))||!is_finite((float)$v)||$v<0||$v>1))throw $bad();
    $safe['verdicts'][$verdict][$key]=$v;
   }
   $out['groups'][$kind][$scanner][$lang]=$safe;
  }
  // Sample-level data is a numeric/categorical projection too, never an engine response dump.
  if(!is_array($data['rows']??null)||count($data['rows'])!==$out['sample_count']*3)throw $bad();
  foreach($data['rows'] as $r){
   if(!is_int($r['row']??null)||$r['row']<1||$r['row']>$out['sample_count']||!in_array($r['scanner']??null,self::SCANNERS,true)||!in_array($r['kind']??null,self::KINDS,true)||!in_array($r['language']??null,self::LANGUAGES,true)||!in_array($r['expected']??null,self::VERDICTS,true)||!in_array($r['status']??null,['ok','unavailable','not_applicable'],true))throw $bad();
   if(($r['status']==='ok'&&!in_array($r['predicted']??null,self::VERDICTS,true))||($r['status']!=='ok'&&($r['predicted']??null)!==null))throw $bad();
   $out['rows'][]=array_intersect_key($r,array_flip(['row','scanner','kind','language','expected','predicted','status']));
  }
  return $out;
 }
}
