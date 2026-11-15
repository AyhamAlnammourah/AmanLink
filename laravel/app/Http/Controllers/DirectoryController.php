<?php
namespace App\Http\Controllers;
use App\Services\Directory\{DirectoryCatalog,DirectoryRecords};
use App\Models\Entity;
use Illuminate\Http\Request;
final class DirectoryController extends Controller
{
    public function index(Request $request,DirectoryCatalog $catalog)
    {
        if(in_array($request->query('lang'),['ar','en'],true)) app()->setLocale($request->query('lang'));
        $filters=$request->validate(['lang'=>'nullable|in:ar,en','q'=>'nullable|string|max:100','type'=>'nullable|in:'.implode(',',DirectoryRecords::TYPES),'country'=>'nullable|regex:/^[A-Z]{2}$/D'],['*'=>__('directory.invalid')]);
        $entities = $catalog->listing($filters);
        return response()->view('directory.index', [
            'entities' => $entities,
            'filters' => $filters,
            'countries' => Entity::published()->distinct()->orderBy('country')->pluck('country'),
            'sources' => $entities->getCollection()->mapWithKeys(fn (Entity $entity) => [
                $entity->id => $catalog->sourceUrls($entity),
            ]),
        ]);
    }
    public function report(Request $request,int $entity,DirectoryCatalog $catalog)
    {
        $request->replace($request->only('reason')); // Never flash unexpected free-text/contact fields on validation failure.
        $v=$request->validate(['reason'=>'required|in:wrong_domain,wrong_phone,wrong_channel,outdated,source_unavailable,other'],['reason.*'=>__('directory.invalid')]);
        $catalog->report($entity,$v['reason']);
        return back()->with('success',__('directory.report_saved'));
    }
}
