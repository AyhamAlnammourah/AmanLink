<?php
namespace Database\Seeders;
use App\Models\{Entity,User};
use App\Services\Directory\DirectoryRecords;
use Carbon\Carbon;
use Illuminate\Database\Seeder;
final class AntiFraudReportingSeeder extends Seeder
{
    public function run(): void
    {
        $data=json_decode(file_get_contents(base_path('../data/entities/reporting_channels_verified.json')),true,512,JSON_THROW_ON_ERROR);
        $reviewed=Carbon::parse($data['source_checked_date'],'Asia/Amman')->startOfDay()->utc();
        $actor=User::where('provider','google')->whereNotNull('email_verified_at')->get()->first(fn($u)=>$u->isAdmin());
        $records=app(DirectoryRecords::class);
        \Illuminate\Support\Facades\DB::transaction(function() use ($data,$reviewed,$actor,$records) {
        foreach(['trc','psd'] as $key) {
            if(Entity::where('seed_key','report-'.$key)->exists()) continue; // Never overwrite owner corrections or renew old dates.
            $row=$data[$key];
            $entity=$records->saveEntity(['name_ar'=>$row['name_ar'],'name_en'=>$row['name_en'],'type'=>'government','country'=>'JO','scope'=>'local','source_kind'=>'official_site','source_url'=>$row['source_url']]);
            $entity->update(['seed_key'=>'report-'.$key]);
            $records->saveChild($entity,'domains',['domain'=>$row['domain'],'kind'=>'website','source_url'=>$row['source_url']]);
            if($key==='psd') continue; // Source inaccessible; no guessed phone/email/channel is imported.
            $records->saveChild($entity,'phones',['number'=>$row['phone'],'purpose'=>'Telecom/postal complaints / شكاوى الاتصالات والبريد','source_url'=>$row['source_url']]);
            foreach(['phone'=>$row['phone'],'website'=>$row['website']] as $kind=>$value) $records->saveChild($entity,'channels',['kind'=>$kind,'value'=>$value,'source_url'=>$row['source_url']]);
            if($actor && $reviewed->lte(now()) && $reviewed->gte(now()->subDays(30))) {
                $records->verify($entity,$actor);
                $entity->update(['verified_at'=>$reviewed]);
                foreach(['domains','phones','channels'] as $relation) $entity->$relation()->update(['verified_at'=>$reviewed]);
            }
        }
        });
    }
}
