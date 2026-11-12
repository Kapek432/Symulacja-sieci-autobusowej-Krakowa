using System;
using System.Linq;

namespace BusReplay.Core
{
    /// <summary>Validated comparison input; raw vehicle IDs remain local to each source.</summary>
    public sealed class ReplayLayerData
    {
        public PositionsData Data {get;private set;}
        public PositionsMeta Metadata {get;private set;}
        public string Source=>Metadata.Source;
        public string ServiceDate {get;private set;}

        public static ReplayLayerData Create(PositionsData data,PositionsMeta meta,NetworkData network,string expectedSource)
        {
            if(!double.IsFinite(data.TMin)||!double.IsFinite(data.TMax)||data.TMax<data.TMin||!double.IsFinite(data.TMax-data.TMin))
                throw new ReplayDataException("Niepoprawny zakres czasu warstwy "+expectedSource);
            if(meta.Source!=expectedSource||data.Sources.Count!=1||!data.Sources.Contains(expectedSource))
                throw new ReplayDataException("Niezgodne zrodlo warstwy "+expectedSource);
            if(meta.OriginLat==null||meta.OriginLon==null||!double.IsFinite(meta.OriginLat.Value)||!double.IsFinite(meta.OriginLon.Value)||
               Math.Abs(meta.OriginLat.Value-network.OriginLat)>1e-7||Math.Abs(meta.OriginLon.Value-network.OriginLon)>1e-7)
                throw new ReplayDataException("Niezgodny origin warstwy "+expectedSource);
            if(string.IsNullOrEmpty(meta.Gtfs)||meta.Gtfs!=network.Gtfs)
                throw new ReplayDataException("Niezgodny GTFS warstwy "+expectedSource);
            if(data.ServiceDates.Count!=1||!data.HasLocalOffset||!data.ConsistentLocalOffset||!double.IsFinite(data.LocalOffsetS))
                throw new ReplayDataException("Niejednoznaczny dzien lub czas warstwy "+expectedSource);
            string day=data.ServiceDates.First();
            if(!string.IsNullOrEmpty(meta.ServiceDate)&&meta.ServiceDate!=day)
                throw new ReplayDataException("Niezgodna data warstwy "+expectedSource);
            meta.ServiceDate=day;
            return new ReplayLayerData{Data=data,Metadata=meta,ServiceDate=day};
        }

        /// <summary>Zmiana scenariusza wymaga tej samej jawnie sparowanej konfiguracji modelu.</summary>
        public static void CheckScenario(ReplayLayerData next,ReplayLayerData previous=null)
        {
            var m=next.Metadata;
            if(next.Source!="sim"||next.Data.SkippedLines>0||
               (m.ModelVariant!="chronological-v1"&&m.ModelVariant!="chronological-v1-scheduled-start-v2")||
               m.MinTravelS==null||!double.IsFinite(m.MinTravelS.Value)||m.MinTravelS<=0||
               string.IsNullOrWhiteSpace(m.RunId)||string.IsNullOrWhiteSpace(m.ScenarioPairId)||m.Seed==null)
                throw new ReplayDataException("Scenariusz wymaga kompletnego eksportu chronologicznego i identyfikatora pary");
            if(previous==null)return;
            var old=previous.Metadata;
            if(next.ServiceDate!=previous.ServiceDate||Math.Abs(next.Data.LocalOffsetS-previous.Data.LocalOffsetS)>.01||
               m.ScenarioPairId!=old.ScenarioPairId||m.Seed!=old.Seed||m.ModelVariant!=old.ModelVariant||m.MinTravelS!=old.MinTravelS)
                throw new ReplayDataException("Scenariusze nie pochodzą z tej samej pary, dnia, seeda i modelu");
        }

        public static void CheckPair(ReplayLayerData first,ReplayLayerData second)
        {
            if(first.Source==second.Source||first.ServiceDate!=second.ServiceDate||Math.Abs(first.Data.LocalOffsetS-second.Data.LocalOffsetS)>.01)
                throw new ReplayDataException("Warstwy nie maja zgodnego dnia obslugi i czasu lokalnego; bez automatycznego przesuwania czasu");
        }
    }
}
