<?php
namespace Database\Seeders;
use App\Models\Entity;
use App\Services\Directory\DirectoryRecords;
use Illuminate\Database\Seeder;
final class OfficialDirectorySeeder extends Seeder
{
    public function run(): void
    {
        $root=base_path('../data/entities');
        if(!is_dir($root) || !glob($root.'/entities*.csv')) throw new \RuntimeException('Directory CSV input unavailable / ملفات CSV للدليل غير متاحة');
        foreach(glob($root.'/entities*.csv') as $path) foreach($this->rows($path) as $row) {
            if(Entity::where('seed_key',$row['seed_key'])->exists()) continue;
            $entity=app(DirectoryRecords::class)->saveEntity($row);
            $entity->update(['seed_key'=>$row['seed_key'],'status'=>str_contains($row['name_en'],'TODO-VERIFY')?'todo_verify':'draft']);
        }
        foreach(['domains','phones','channels','notes'] as $kind) foreach(glob($root.'/'.$kind.'*.csv') as $path) foreach($this->rows($path) as $row) {
            $entity=Entity::where('seed_key',$row['entity_key'])->firstOrFail();
            $key=match($kind){'domains'=>'domain','phones'=>'number','channels'=>'value',default=>'note_en'};
            if(!$entity->$kind()->where($key,$row[$key])->exists()) app(DirectoryRecords::class)->saveChild($entity,$kind,$row);
        }
    }
    private function rows(string $path): \Generator
    {
        $handle=fopen($path,'rb');
        try { $head=fgetcsv($handle,0,',','"',''); if(!$head) return;
            $head[0]=preg_replace('/^\xEF\xBB\xBF/','',$head[0]);
            while(($row=fgetcsv($handle,0,',','"',''))!==false) { if($row===[null]) continue;
                if(count($row)!==count($head)) throw new \RuntimeException('Invalid directory CSV columns');
                yield array_combine($head,$row);
            }
        } finally { fclose($handle); }
    }
}
