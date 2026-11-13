<?php
namespace App\Services\Scan;

/** Routing certainty is ordinal rule strength, not a probability or security verdict. */
final readonly class DetectionResult implements \JsonSerializable {
    public function __construct(public string $type,public string $confidence,public array $evidence,public array $alternatives,public string $routed_scanner) {}
    public function toArray():array {return ['type'=>$this->type,'confidence'=>$this->confidence,'evidence'=>$this->evidence,'alternatives'=>$this->alternatives,'routed_scanner'=>$this->routed_scanner];}
    public function jsonSerialize():array {return $this->toArray();}
}
