<?php
namespace App\Services\Directory;
use App\Models\EntityPhone;
use App\Services\EngineClient;
final class DirectoryMatcher
{
    public function __construct(private EngineClient $engine) {}
    public function match_domain(string $domain): array
    {
        if (strlen($domain)>1024 || !preg_match('/^[\pL\pM\pN.-]+$/uD',$domain)) return ['status'=>'inconclusive','match'=>null];
        try {
            $response=$this->engine->request()->timeout(8)->post($this->engine->url('internal/directory/match'),['domain'=>$domain]);
            $data=$response->json();
            if (!$response->successful() || !is_array($data) || !in_array($data['match'] ?? null,['exact','lookalike','none'],true)) throw new \RuntimeException();
            return $data;
        } catch (\Throwable) { return ['status'=>'unavailable','match'=>null]; }
    }
    public function match_phone(string $number): array
    {
        $number=strtr($number,array_combine(preg_split('//u','٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹',-1,PREG_SPLIT_NO_EMPTY),str_split('01234567890123456789')));
        $number=preg_replace('/[\s().-]/u','',$number);
        if (!preg_match('/^\+?[0-9]{3,15}$/D',$number)) return ['status'=>'inconclusive','match'=>null];
        $rows=EntityPhone::query()->where('entity_phones.status','verified')->whereNotNull('entity_phones.verified_at')->whereNotNull('entity_phones.verified_by')
            ->join('entities','entities.id','=','entity_phones.entity_id')->where('entities.status','verified')->whereNotNull('entities.verified_at')->whereNotNull('entities.verified_by')
            ->whereNotNull('entities.source_url')
            ->where('number',$number)->get(['entities.id','entities.name_ar','entities.name_en','entity_phones.source_url','entity_phones.verified_at']);
        return ['status'=>'ok','match'=>$rows->isEmpty()?'none':'exact','entities'=>$rows->toArray(),
            'explanation'=>['ar'=>'المطابقة لا تثبت هوية المتصل؛ يمكن انتحال الأرقام.','en'=>'A match does not authenticate a caller; phone numbers can be spoofed.']];
    }
}
