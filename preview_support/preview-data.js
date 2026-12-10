/* [미리보기 전용] 실제 DB/API를 사용하지 않는 로컬 예시 데이터.
 * 이 파일은 preview/에만 복사됩니다. 실제 서버에서는 로드하지 않습니다.
 * 요청 주소 → 예시 JSON → 기존 UI 렌더러 순서로 동작합니다.
 */
(() => {
  'use strict';
  if (!window.popcornStaticPreview) return;
  const genres = ['액션','드라마','SF','멜로/로맨스','스릴러','코미디','공포','판타지','애니메이션','모험','범죄','미스터리','가족','다큐멘터리','음악','전쟁','역사','서부','스포츠','기타','에로','실험','뮤지컬','공연실황','서스펜스','느와르','무협','서사','블랙코미디','컬트'];
  const titles = ['우주의 여행','별빛 도시','마지막 탐험','푸른 바다','사라진 시간','봄날의 약속','달의 정원','기억의 조각','비밀의 문','새로운 시작','밤하늘','오래된 편지'];
  const people = Array.from({length:8}, (_,i) => ({kmrd_person_id:`preview-person-${i+1}`,name:`예시 인물 ${i+1}`,original_name:`Sample Person ${i+1}`,roles:[{category:i===0?'감독':'출연',role:i===0?'감독':'배우'}]}));
  const movies = Array.from({length:180},(_,i) => ({kmrd_movie_id:`preview-${i+1}`,title:`${titles[i%titles.length]} ${Math.floor(i/titles.length)+1} (예시)`,original_title:`Sample Film ${i+1}`,year:String(2024-i%25),genres:[genres[i%genres.length], 'SF'].filter((g,n,a)=>a.indexOf(g)===n),countries:['한국'],grade:'12세 이상 관람가 (예시)',rating_average:8.5-(i%20)/10,rating_count:200-i,overview:'이 줄거리는 화면과 더보기 버튼을 확인하기 위한 가상 문장입니다. 실제 영화 정보나 실제 관람등급이 아닙니다. '.repeat(5),people,trailers:[],roles:[{category:'출연',role:'배우'}]}));
  // 응답 형식은 기존 프런트엔드가 요구하는 구조만 흉내 냅니다. 실제 인증/저장 요청은 성공 처리하지 않습니다.
  const json = (data,status=200) => Promise.resolve(new Response(JSON.stringify(data),{status,headers:{'Content-Type':'application/json'}}));
  window.popcornPreviewFetch = (input,options={}) => {
    const url = new URL(typeof input==='string'?input:input.url,document.baseURI);
    const p = url.searchParams, path=url.pathname;
    if (!path.startsWith('/api/')) return fetch(input,options);
    if (path==='/api/health') return json({version:'1.0.22 (정적 미리보기)',providers:{},credentials_configured:false,env_file_exists:false,preview:true});
    if (path==='/api/catalog/home') return json({source:'KMRD',preview:true,movie_count:movies.length,top:movies.slice(0,10),genres,sections:genres.slice(0,6).map((genre,i)=>({genre,movies:movies.filter(m=>m.genres.includes(genre)).slice(0,6)}))});
    if (path==='/api/catalog/search') {
      const q=(p.get('q')||'').toLowerCase(), selected=p.getAll('genre'), page=Math.max(1,Number(p.get('page'))||1), size=Math.max(1,Number(p.get('size'))||24);
      const list=p.get('kind')==='people'?people.filter(x=>!q||x.name.toLowerCase().includes(q)||x.original_name.toLowerCase().includes(q)):movies.filter(x=>(!q||x.title.toLowerCase().includes(q)||x.original_title.toLowerCase().includes(q))&&selected.every(g=>x.genres.includes(g)));
      return json({source:'KMRD',preview:true,items:list.slice((page-1)*size,page*size),total:list.length,page,page_size:size,genres});
    }
    if (path==='/api/catalog/movie') {const id=p.get('movie_id');return json({... (movies.find(x=>x.kmrd_movie_id===id)||movies[0]),kmrd_movie_id:id,source:'KMRD',preview:true});}
    if (path==='/api/catalog/person-movies') {const id=p.get('person_id');return json({source:'KMRD',preview:true,person:{...(people.find(x=>x.kmrd_person_id===id)||people[0]),kmrd_person_id:id},movies:movies.slice(0,6)});}
    if (path==='/api/catalog/person-roles') {const offset=Number(p.get('offset'))||0,items=movies.slice(0,6).slice(offset,offset+6);return json({person_id:p.get('person_id'),items,next_offset:offset+items.length,status:'ok',failed:0});}
    if (path==='/api/catalog/artwork'||path==='/api/catalog/person-profile') return json({preview:true});
    if (path==='/api/catalog/trailers') return json({trailers:[],items:[],exhausted:true,preview:true});
    if (path==='/api/auth/session') return json({authenticated:false},401);
    if (path==='/api/providers/check') return json({providers:[],preview:true});
    return json({detail:'미리보기 전용: 실제 서버 기능은 연결되지 않았습니다.'},503);
  };
  // 미구현 폼이 Live Server에 GET으로 개인정보를 보내지 못하도록 기본 제출만 차단합니다.
  window.addEventListener('submit',event=>{if(!event.defaultPrevented)event.preventDefault();});
})();
