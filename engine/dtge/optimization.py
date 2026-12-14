"""Runtime performance monitoring and adaptive quality policy for DTGE."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Callable

@dataclass(frozen=True)
class PerformanceSnapshot:
    fps: float
    frame_time_ms: float
    average_frame_time_ms: float
    quality_level: int
    dropped_frame: bool

class DTGEOptimizer:
    """Low-overhead frame monitor; apps control how quality changes affect scenes."""
    def __init__(self, target_fps: int = 60, sample_window: int = 90, adaptive: bool = True):
        self.target_fps=max(15,int(target_fps)); self.sample_window=max(10,int(sample_window))
        self.adaptive=bool(adaptive); self._samples=[]; self._slow=0; self._fast=0
        self.quality_level=2; self._listeners: list[Callable[[int],None]]=[]
        self.snapshot=PerformanceSnapshot(0.0,0.0,0.0,2,False)
    def add_quality_listener(self, callback):
        if callback not in self._listeners: self._listeners.append(callback)
    def remove_quality_listener(self, callback):
        if callback in self._listeners: self._listeners.remove(callback)
    def set_quality_level(self, level: int):
        level=max(0,min(2,int(level)))
        if level==self.quality_level: return
        self.quality_level=level
        for callback in tuple(self._listeners): callback(level)
    def update(self, delta_time: float):
        dt=max(0.0,float(delta_time))
        if dt>0:
            self._samples.append(dt)
            if len(self._samples)>self.sample_window: self._samples.pop(0)
        avg=sum(self._samples)/len(self._samples) if self._samples else 0.0
        budget=1.0/self.target_fps
        if self.adaptive and len(self._samples)>=self.sample_window:
            if avg>budget*1.18: self._slow+=1; self._fast=0
            elif avg<budget*0.82: self._fast+=1; self._slow=0
            else: self._slow=max(0,self._slow-1); self._fast=max(0,self._fast-1)
            if self._slow>=self.sample_window:
                self.set_quality_level(self.quality_level-1); self._slow=0
            elif self._fast>=self.sample_window*2:
                self.set_quality_level(self.quality_level+1); self._fast=0
        self.snapshot=PerformanceSnapshot(1.0/avg if avg else 0.0,dt*1000,avg*1000,
                                          self.quality_level,dt>budget*1.5)
        return self.snapshot
    def reset(self):
        self._samples.clear(); self._slow=self._fast=0
