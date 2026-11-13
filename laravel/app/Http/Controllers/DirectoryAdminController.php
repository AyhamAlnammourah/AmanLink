<?php
namespace App\Http\Controllers;
use App\Models\Entity;
use App\Services\Directory\DirectoryRecords;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\DB;
final class DirectoryAdminController extends Controller
{
    public function index()
    {
        return view('directory.admin',['entities'=>Entity::orderByDesc('id')->paginate(20),'reports'=>DB::table('directory_error_reports')->where('status','open')->orderBy('id')->limit(50)->get()]);
    }
    public function create() { return view('directory.edit',['entity'=>new Entity(),'editing'=>null,'editingKind'=>null]); }
    public function edit(Request $request,Entity $entity)
    {
        $v=$request->validate(['kind'=>'nullable|in:domains,phones,channels,notes','row'=>'nullable|integer|min:1']);
        $kind=$v['kind'] ?? null;
        $editing=$kind && isset($v['row']) ? $entity->$kind()->findOrFail($v['row']) : null;
        return view('directory.edit',compact('entity','editing')+['editingKind'=>$kind]);
    }
    public function store(Request $request,DirectoryRecords $records)
    {
        $entity=$records->saveEntity($request->all());
        return redirect()->route('directory.admin.edit',$entity)->with('success',__('directory.saved'));
    }
    public function update(Request $request,Entity $entity,DirectoryRecords $records)
    {
        $records->saveEntity($request->all(),$entity);
        return back()->with('success',__('directory.saved'));
    }
    public function child(Request $request,Entity $entity,string $kind,DirectoryRecords $records)
    {
        $v=$request->validate(['row_id'=>'nullable|integer|min:1']);
        $records->saveChild($entity,$kind,$request->all(),$v['row_id'] ?? null);
        return redirect()->route('directory.admin.edit',$entity)->with('success',__('directory.saved'));
    }
    public function deleteChild(Request $request,Entity $entity,string $kind,int $row,DirectoryRecords $records)
    {
        $request->validate(['confirm'=>'accepted'],['confirm.*'=>__('directory.invalid')]);
        $records->deleteChild($entity,$kind,$row);
        return redirect()->route('directory.admin.edit',$entity)->with('success',__('directory.saved'));
    }
    public function verify(Request $request,Entity $entity,DirectoryRecords $records)
    {
        $request->validate(['confirm_source'=>'accepted','confirm_public'=>'accepted','confirm_health'=>'accepted'],['*'=>__('directory.invalid')]);
        $records->verify($entity,$request->user());
        return back()->with('success',__('directory.verified'));
    }
    public function destroy(Request $request,Entity $entity,DirectoryRecords $records)
    {
        $request->validate(['confirm'=>'accepted'],['confirm.*'=>__('directory.invalid')]);
        $records->deleteEntity($entity);
        return redirect()->route('directory.admin')->with('success',__('directory.saved'));
    }
    public function resolve(Request $request,int $report)
    {
        $request->validate(['confirm'=>'accepted'],['confirm.*'=>__('directory.invalid')]);
        DB::table('directory_error_reports')->where('id',$report)->update(['status'=>'closed']);
        return back()->with('success',__('directory.saved'));
    }
}
