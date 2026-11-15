<?php
namespace App\Services\Directory;
use App\Models\Entity;
use Illuminate\Support\Facades\DB;
final class DirectoryCatalog
{
    public function listing(array $filters)
    {
        $query=Entity::published()->with(array_fill_keys(['domains','phones','channels','notes'],fn($q)=>$q->where('status','verified')->whereNotNull('verified_at')->whereNotNull('verified_by')));
        if (!empty($filters['q'])) { $term='%'.mb_strtolower($filters['q']).'%'; $query->where(fn($q)=>$q->whereRaw('LOWER(name_en) LIKE ?',[$term])->orWhereRaw('LOWER(name_ar) LIKE ?',[$term])); }
        if (!empty($filters['type'])) $query->where('type',$filters['type']);
        if (!empty($filters['country'])) $query->where('country',$filters['country']);
        return $query->orderBy('name_en')->paginate(15)->withQueryString();
    }

    public function sourceUrls(Entity $entity): array
    {
        return collect([$entity->source_url])
            ->concat($entity->domains->pluck('source_url'))
            ->concat($entity->phones->pluck('source_url'))
            ->concat($entity->channels->pluck('source_url'))
            ->filter()
            ->unique()
            ->values()
            ->all();
    }

    public function report(int $id,string $reason): void
    {
        Entity::published()->findOrFail($id);
        DB::table('directory_error_reports')->insert(['entity_id'=>$id,'reason'=>$reason,'status'=>'open','reported_at'=>now()]);
    }
}
