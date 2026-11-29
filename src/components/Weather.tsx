import { useEffect, useState, type FormEvent, type ReactNode } from 'react';
import {
  AlertCircle,
  Cloud,
  CloudFog,
  CloudLightning,
  CloudMoon,
  CloudRain,
  CloudSnow,
  CloudSun,
  Droplets,
  MapPin,
  Moon,
  RefreshCw,
  Search,
  Sun,
  Thermometer,
  Wind,
} from 'lucide-react';
import { GlassCard } from './GlassCard';

interface DailyWeather {
  date: string;
  minTemp: number;
  maxTemp: number;
  description: string;
  main: string;
  icon: string;
  avgHumidity: number;
  precipitationChance: number;
  rainMm: number;
  snowMm: number;
}

interface WeatherData {
  source: string;
  updatedAt: string;
  location: {
    name: string;
    country: string;
    resolvedName?: string;
    input?: string;
    source?: string;
    timezone: number;
  };
  current: {
    temp: number;
    feelsLike: number;
    minTemp: number;
    maxTemp: number;
    humidity: number;
    pressure: number | null;
    windSpeed: number;
    windGust: number | null;
    clouds: number;
    visibilityKm: number | null;
    description: string;
    main: string;
    icon: string;
    rainMm: number;
    snowMm: number;
    observedAt: string;
  };
  daily: DailyWeather[];
  notes: string[];
}

function formatDay(date: string) {
  const d = new Date(`${date}T00:00:00`);
  const dayNames = ['일', '월', '화', '수', '목', '금', '토'];
  return `${d.getMonth() + 1}/${d.getDate()} (${dayNames[d.getDay()]})`;
}

function formatTime(iso: string, timezone: number) {
  const d = new Date(new Date(iso).getTime() + timezone * 1000);
  if (Number.isNaN(d.getTime())) return '-';
  return `${String(d.getUTCHours()).padStart(2, '0')}:${String(d.getUTCMinutes()).padStart(2, '0')}`;
}

function WeatherSymbol({ icon, description, className = '' }: { icon: string; description: string; className?: string }) {
  const night = icon.endsWith('n');
  const code = icon.slice(0, 2);
  const Symbol = code === '01' ? (night ? Moon : Sun)
    : code === '02' ? (night ? CloudMoon : CloudSun)
    : code === '09' || code === '10' ? CloudRain
    : code === '11' ? CloudLightning
    : code === '13' ? CloudSnow
    : code === '50' ? CloudFog : Cloud;
  const color = code === '01' || code === '02'
    ? 'text-amber-500 dark:text-amber-300'
    : 'text-sky-600 dark:text-sky-200';
  return <Symbol role="img" aria-label={description} data-weather-icon={icon} strokeWidth={1.5} className={`${color} ${className}`} />;
}

function formatMillimeters(value: number) {
  return `${Number(value.toFixed(1))}mm`;
}

function userWeatherError(error: { message: string; code?: string }) {
  if (error.code === 'CITY_NOT_FOUND') {
    return '도시를 찾지 못했습니다. 도시 이름을 영어로 입력해보세요.';
  }
  return '날씨 정보를 불러오지 못했습니다. 잠시 후 다시 시도해보세요.';
}

function WeatherLoading() {
  return (
    <GlassCard className="p-6 sm:p-8" role="status" aria-label="날씨 불러오는 중">
      <div className="animate-pulse space-y-6">
        <div className="h-5 w-28 rounded bg-black/10 dark:bg-white/10" />
        <div className="h-24 w-52 rounded-lg bg-black/10 dark:bg-white/10" />
        <div className="h-4 w-44 rounded bg-black/10 dark:bg-white/10" />
      </div>
    </GlassCard>
  );
}

function StatItem({ icon, label, value }: { icon: ReactNode; label: string; value: string }) {
  return (
    <div className="flex min-w-0 items-center gap-3 py-3 sm:px-5">
      <span className="shrink-0 text-[#1f6f68] dark:text-sky-200">{icon}</span>
      <div className="flex min-w-0 flex-wrap items-baseline gap-x-3 gap-y-1">
        <span className="text-sm text-gray-500 dark:text-slate-300">{label}</span>
        <span className="text-lg font-bold tabular-nums text-[#202326] dark:text-[#f2eee7]">{value}</span>
      </div>
    </div>
  );
}

export function Weather() {
  const [cityInput, setCityInput] = useState('서울');
  const [city, setCity] = useState('서울');
  const [data, setData] = useState<WeatherData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<{ message: string; code?: string } | null>(null);
  const [retryKey, setRetryKey] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    setError(null);

    fetch(`/api/weather?city=${encodeURIComponent(city)}`, { signal: controller.signal })
      .then(async response => {
        const json = await response.json();
        if (!response.ok || !json.success) {
          throw Object.assign(new Error(json.error || '날씨 정보를 불러오지 못했습니다.'), {
            code: json.code,
          });
        }
        setData(json.data);
      })
      .catch(err => {
        if (err.name === 'AbortError') return;
        setError({
          message: err.message || '날씨 정보를 불러오지 못했습니다.',
          code: err.code,
        });
        setData(null);
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });

    return () => controller.abort();
  }, [city, retryKey]);

  const today = data?.daily.find(day => day.date === new Date(new Date(data.updatedAt).getTime() + data.location.timezone * 1000).toISOString().slice(0, 10));
  const sourceName = data?.source === 'KMA' ? '기상청' : data?.source === 'OpenWeather' ? 'OpenWeather' : data?.source;

  const submitCity = (event: FormEvent) => {
    event.preventDefault();
    const nextCity = cityInput.trim();
    if (!nextCity) return;
    if (nextCity === city) setRetryKey(key => key + 1);
    else setCity(nextCity);
  };

  return (
    <div className="p-4 md:p-6 max-w-7xl mx-auto space-y-6">
      <div className="flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
        <div>
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-[#232323] text-white dark:bg-[#d7a36f] dark:text-[#111316]">
              <CloudSun size={20} />
            </div>
            <div>
              <h2 className="text-xl font-bold text-gray-800 dark:text-white">날씨</h2>
              <p className="text-sm text-gray-500 dark:text-white/40 mt-1">도시별 현재 날씨와 예보</p>
            </div>
          </div>
        </div>
        <form onSubmit={submitCity} className="flex w-full gap-2 sm:w-auto">
          <div className="relative flex-1 sm:w-64">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 text-[#8a8479] dark:text-[#8f8a80]" size={16} />
            <input
              value={cityInput}
              onChange={event => setCityInput(event.target.value)}
              placeholder="도시 검색"
              aria-label="날씨를 조회할 도시"
              className="h-10 w-full rounded-lg border border-[#ded9cf] bg-[#fbfaf6]/72 pl-9 pr-3 text-sm text-[#202326] outline-none transition focus:border-[#b7ada0] focus:ring-2 focus:ring-[#c83a32]/15 dark:border-white/10 dark:bg-[#111316]/58 dark:text-[#f2eee7] dark:focus:border-[#ba9a74]/60"
            />
          </div>
          <button
            type="submit"
            disabled={loading}
            className="h-10 rounded-lg bg-[#232323] px-4 text-sm font-bold text-white transition hover:bg-[#111] dark:bg-[#d7a36f] dark:text-[#111316] dark:hover:bg-[#e2b989]"
          >
            조회
          </button>
          <button
            type="button"
            disabled={loading}
            onClick={() => setRetryKey(key => key + 1)}
            className="flex h-10 w-10 items-center justify-center rounded-lg border border-[#ded9cf] bg-white/34 text-[#6f6a60] transition hover:bg-[#ebe8df] dark:border-white/10 dark:bg-white/[0.04] dark:text-[#b8b0a5] dark:hover:bg-white/[0.08]"
            title="새로고침"
          >
            <RefreshCw size={16} className={loading ? 'animate-spin' : ''} />
          </button>
        </form>
      </div>

      {loading && <WeatherLoading />}

      {!loading && error && (
        <GlassCard className="p-6">
          <div className="flex items-start gap-3">
            <AlertCircle className="mt-0.5 text-[#c83a32] dark:text-[#d7a36f]" size={20} />
            <div>
              <p className="text-sm font-bold text-gray-800 dark:text-white">날씨 정보를 표시할 수 없습니다</p>
              <p className="mt-1 text-sm text-gray-500 dark:text-white/45">{userWeatherError(error)}</p>
              <p className="mt-3 text-xs text-gray-400 dark:text-white/30">지원 예시: 서울, Busan, Tokyo, Madrid, New York</p>
            </div>
          </div>
        </GlassCard>
      )}

      {!loading && data && (
        <>
          <GlassCard className="overflow-hidden p-5 sm:p-7">
            <div className="grid gap-6 lg:grid-cols-[1.1fr_0.9fr] lg:gap-8">
              <div>
                <div className="flex items-center gap-2 text-base font-semibold text-[#6f6a60] dark:text-slate-200">
                  <MapPin size={19} className="shrink-0" />
                  <span className="truncate">{data.location.name}{data.location.country && data.location.country !== 'KR' ? `, ${data.location.country}` : ''}</span>
                </div>
                <div className="mt-4 flex items-center justify-between gap-4">
                  <div>
                    <div className="flex items-baseline gap-2">
                      <span className="text-6xl font-extrabold tracking-tight tabular-nums text-[#202326] dark:text-[#f2eee7] sm:text-7xl">{data.current.temp}</span>
                      <span className="text-2xl font-semibold text-gray-500 dark:text-slate-300">°C</span>
                    </div>
                    <p className="mt-2 text-lg font-bold text-[#c83a32] dark:text-[#d7a36f]">{data.current.description}</p>
                    <p className="mt-1 text-sm text-gray-500 dark:text-slate-300">체감 {data.current.feelsLike}°</p>
                  </div>
                  <WeatherSymbol icon={data.current.icon} description={data.current.description} className="mr-2 h-20 w-20 shrink-0 sm:mr-6 sm:h-28 sm:w-28" />
                </div>
                <p className="mt-5 text-xs text-gray-500 dark:text-slate-400">
                  {formatTime(data.updatedAt, data.location.timezone)} 갱신 · {sourceName}
                </p>
              </div>
              <div className="border-t border-[#ded9cf] pt-5 dark:border-white/15 lg:border-l lg:border-t-0 lg:pl-8 lg:pt-0">
                <h3 className="text-base font-bold text-gray-800 dark:text-white sm:text-lg">오늘 예보</h3>
                <div className="mt-5 flex items-center gap-3">
                  <Thermometer size={24} className="shrink-0 text-[#c83a32] dark:text-[#d7a36f]" />
                  <p className="text-sm text-gray-600 dark:text-slate-300 sm:text-base">
                    최저 <strong className="ml-1 text-lg text-[#1f6f68] dark:text-sky-200">{today ? `${today.minTemp}°` : '—'}</strong>
                    <span className="mx-3 text-gray-400 dark:text-slate-500">/</span>
                    최고 <strong className="ml-1 text-lg text-[#c83a32] dark:text-[#efb184]">{today ? `${today.maxTemp}°` : '—'}</strong>
                  </p>
                </div>
                <div className="mt-4 flex items-center gap-3">
                  <Droplets size={24} className="shrink-0 text-[#1f6f68] dark:text-sky-200" />
                  <p className="text-sm text-gray-600 dark:text-slate-300 sm:text-base">강수확률 <strong className="ml-2 text-xl tabular-nums text-[#202326] dark:text-[#f2eee7]">{today ? `${today.precipitationChance}%` : '—'}</strong></p>
                </div>
                {!today && <p className="mt-3 text-xs text-gray-500 dark:text-slate-400">오늘 예보가 제공되지 않았습니다.</p>}
                {data.notes.filter(note => note !== data.current.description).map((note, idx) => (
                  <p key={idx} className="mt-3 text-xs leading-5 text-gray-500 dark:text-slate-400">{note}</p>
                ))}
              </div>
            </div>
          </GlassCard>

          <section aria-labelledby="daily-forecast-heading">
            <div className="mb-4 flex items-baseline justify-between gap-3">
              <h3 id="daily-forecast-heading" className="text-lg font-bold text-gray-800 dark:text-white">{data.daily.length ? `${data.daily.length}일 예보` : '일별 예보'}</h3>
              <span className="text-xs text-gray-500 dark:text-slate-400">일별 기온과 강수확률</span>
            </div>
            <div className="scrollbar-hidden -mx-4 flex snap-x snap-mandatory scroll-px-4 gap-3 overflow-x-auto px-4 pb-1 sm:mx-0 sm:grid sm:grid-cols-2 sm:overflow-visible sm:px-0 sm:pb-0 lg:grid-cols-5">
              {data.daily.length === 0 && <GlassCard className="p-5 text-sm text-gray-500 dark:text-slate-400 lg:col-span-5">일별 예보가 제공되지 않았습니다.</GlassCard>}
              {data.daily.map(day => (
                <GlassCard key={day.date} className="min-w-[78%] snap-start p-4 sm:min-w-0">
                  <p className="text-sm font-bold text-[#202326] dark:text-[#f2eee7]">{formatDay(day.date)}</p>
                  <div className="my-5 flex items-center gap-3">
                    <WeatherSymbol icon={day.icon} description={day.description} className="h-10 w-10 shrink-0" />
                    <p className="text-sm font-medium text-gray-600 dark:text-slate-200">{day.description}</p>
                  </div>
                  <p className="flex flex-wrap items-baseline gap-x-2 gap-y-1 text-xs text-gray-500 dark:text-slate-400">
                    <span>최저 <strong className="text-lg tabular-nums text-[#1f6f68] dark:text-sky-200">{day.minTemp}°</strong></span>
                    <span className="text-gray-300 dark:text-white/20">|</span>
                    <span>최고 <strong className="text-lg tabular-nums text-[#c83a32] dark:text-[#efb184]">{day.maxTemp}°</strong></span>
                  </p>
                  <p className="mt-3 flex items-center gap-2 text-xs text-gray-500 dark:text-slate-300">
                    <Droplets size={15} className="shrink-0" />강수확률 <strong className="text-sm tabular-nums text-[#202326] dark:text-[#f2eee7]">{day.precipitationChance}%</strong>
                  </p>
                </GlassCard>
              ))}
            </div>
          </section>

          <GlassCard className="px-5 py-3 sm:flex sm:flex-wrap sm:items-center sm:gap-x-4">
            <h3 className="mb-2 text-base font-bold text-gray-800 dark:text-white sm:mb-0 sm:py-3">상세 관측</h3>
            <div className="grid flex-1 divide-y divide-[#ded9cf] dark:divide-white/15 sm:grid-cols-3 sm:divide-x sm:divide-y-0">
              <StatItem icon={<Droplets size={23} />} label="습도" value={`${data.current.humidity}%`} />
              <StatItem icon={<Wind size={23} />} label="풍속" value={`${data.current.windSpeed} m/s`} />
              <StatItem icon={<CloudRain size={23} />} label="관측 강수량" value={formatMillimeters(data.current.rainMm + data.current.snowMm)} />
            </div>
          </GlassCard>

        </>
      )}
    </div>
  );
}
