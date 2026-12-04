export class CampusApiError extends Error {}
export class SessionExpiredError extends CampusApiError {}

export function sanitizeCookieHeader(cookieHeader: string): string;
export function parseEasWeeks(zcRaw: string): number[];

export interface ParsedEasCourse {
  code: string;
  name: string;
  dayOfWeek: number;
  beginPeriod: number;
  endPeriod: number;
  weeks: number[];
}

export class HitszEasWebClient {
  constructor(baseUrl: string, cookieHeader: string);
  fetchProfile(): Promise<Record<string, unknown>>;
  fetchTerms(): Promise<Array<Record<string, unknown>>>;
  fetchTimetable(yearCode: string, termCode: string): Promise<ParsedEasCourse[]>;
  fetchGpa(): Promise<Record<string, unknown>>;
  fetchRequiredCreditProgress(): Promise<Record<string, unknown>>;
  fetchExams(yearCode?: string, termCode?: string): Promise<Array<Record<string, unknown>>>;
  addFavorite(permissionCode: string): Promise<Record<string, unknown>>;
  removeFavorite(permissionCode: string): Promise<Record<string, unknown>>;
  addScheduleItem(title: string, content: string, timeStr: string, categoryCode: string, visible?: string): Promise<Record<string, unknown>>;
  deleteScheduleItem(scheduleId: string): Promise<Record<string, unknown>>;
}

export class HitszEasMobileClient {
  constructor(baseUrl: string, bearerValue?: string, cookieHeader?: string, roleCode?: string);
  queryRsaSetting(preloginBasicAuth: string): Promise<Record<string, unknown>>;
  fetchRsaKey(preloginBasicAuth: string): Promise<Record<string, unknown>>;
  loginLdap(username: string, password: string, preloginBasicAuth: string): Promise<Record<string, unknown>>;
  fetchTerms(): Promise<Array<Record<string, unknown>>>;
  fetchWeeks(yearCode: string, termCode: string): Promise<Array<Record<string, unknown>>>;
  fetchDaySchedule(dateStr: string): Promise<Array<Record<string, unknown>>>;
  fetchScheduleOverview(dateStr: string): Promise<Array<Record<string, unknown>>>;
  fetchScores(yearCode: string, termCode: string, flag?: string): Promise<Array<Record<string, unknown>>>;
  fetchGpaSummary(pylx?: string): Promise<Record<string, unknown>>;
  fetchClassroomOccupancy(dateStr: string, buildingCode: string): Promise<Array<Record<string, unknown>>>;
}

export class CampusCardClient {
  constructor(baseUrl: string, portalHeaderValue: string);
  fetchBalanceCents(): Promise<number>;
  fetchTransactions(page?: number, pageSize?: number): Promise<{ total: number; rows: Array<Record<string, unknown>> }>;
  fetchWorkNotices(page?: number, pageSize?: number): Promise<unknown[]>;
  fetchAppEntrances(): Promise<Array<Record<string, unknown>>>;
  fetchBookBorrows(page?: number, pageSize?: number): Promise<{ total: number; rows: Array<Record<string, unknown>> }>;
}

export const LibrarySmartWallSigner: {
  SIGN_SALT: string;
  LANG: string;
  md5Hex(value: string): string;
  signedUrl(baseUrl: string, path: string, seed: string): string;
};

export const SilentPodSigner: {
  SIGN_SALT: string;
  LANG: string;
  signedUrl(
    baseUrl: string,
    path: string,
    queryPairs: Array<[string, string]>,
    nonce: string,
    trackingId: string,
    bodyFields?: Record<string, string>,
  ): string;
};

export class GraderClient {
  constructor(baseUrl: string, sessionIdValue: string);
  fetchSnapshot(): Promise<{
    user: Record<string, unknown>;
    courses: Array<Record<string, unknown>>;
    assignments: Array<Record<string, unknown> & { submitted: boolean }>;
  }>;
}

export interface GeniusTaAssignmentItem {
  id: string;
  courseId: string;
  title: string;
  dueDate: string | null;
  status: string;
  submitted: boolean;
}

export class GeniusTaClient {
  constructor(baseUrl: string, sessionId: string, cookieValue: string);
  fetchAssignments(): Promise<GeniusTaAssignmentItem[]>;
}

export class TeacherHoaClient {
  constructor(teacherBaseUrl: string, hoaBaseUrl: string);
  searchTeachers(name: string): Promise<Array<Record<string, unknown>>>;
  searchHoaCourses(keyword: string, campus?: string): Promise<Array<Record<string, unknown>>>;
  previewHoaCourse(courseCode: string, ops: Array<Record<string, unknown>>, campus?: string): Promise<Record<string, unknown>>;
}

export class XuegongClient {
  constructor(baseUrl: string, cookieHeader: string);
  fetchProfile(): Promise<Record<string, unknown>>;
  fetchApplications(): Promise<Array<Record<string, unknown>>>;
  fetchScholarshipHistory(): Promise<Array<Record<string, unknown>>>;
  fetchLeaveRecords(): Promise<Array<Record<string, unknown>>>;
}

export class ServiceHallClient {
  constructor(baseUrl: string, cookieHeader: string);
  listServices(pageNo?: number, pageSize?: number): Promise<Record<string, unknown>>;
  fetchPendingTasks(pageNo?: number): Promise<Record<string, unknown>>;
}

export class FuwuHitClient {
  constructor(baseUrl: string, cookieHeader: string, signKey?: string);
  fetchBaseinfo(): Promise<Record<string, unknown>>;
  listSessions(status?: string, page?: number): Promise<Record<string, unknown>>;
  listTasks(taskType?: number, queryType?: number, page?: number): Promise<Record<string, unknown>>;
}

export class CasPersonalCenterClient {
  constructor(baseUrl: string, cookieHeader: string, refererHeader?: string);
  fetchBasicInfo(): Promise<Record<string, unknown>>;
  fetchLatestApps(): Promise<Array<Record<string, unknown>>>;
  isOtpBound(): Promise<boolean>;
}

export class ZsbAdmissionsClient {
  constructor(baseUrl?: string);
  fetchYears(): Promise<Array<Record<string, unknown>>>;
  fetchProvinces(ndId: string): Promise<Array<Record<string, unknown>>>;
  fetchEnrollmentPlans(form?: Record<string, string>): Promise<Array<Record<string, unknown>>>;
  fetchHistoricalScores(form?: Record<string, string>): Promise<Array<Record<string, unknown>>>;
  fetchHistoricalScoreSummary(ndId: string, provinceCode?: string): Promise<Array<Record<string, unknown>>>;
}

export class UtszMiniAppClient {
  constructor(baseUrl?: string, synjonesAuth?: string, accessSource?: string);
  queryCard(): Promise<Array<Record<string, unknown>>>;
  fetchTurnover(
    current?: number,
    size?: number,
    filters?: { timeFrom?: string; timeTo?: string; type?: string; sortFields?: string; sortType?: string },
  ): Promise<Record<string, unknown>>;
  fetchTurnoverTypes(): Promise<Array<Record<string, unknown>>>;
  fetchTurnoverCount(timeFrom: string, timeTo: string): Promise<Record<string, number>>;
  fetchDailySpending(dateStr: string, dateType?: string, statType?: string): Promise<Record<string, number>>;
  fetchNotices(current?: number, size?: number, sendType?: string): Promise<Record<string, unknown>>;
  fetchUnreadMessageCount(): Promise<number>;
  fetchSubscriptions(): Promise<Array<Record<string, unknown>>>;
  queryUtilityBalance(feeitemid: number, building: string, floor: string, room: string): Promise<Record<string, unknown>>;
}

export class UtszSportsCenterClient {
  constructor(baseUrl?: string, cookieHeader?: string, consoleAppid?: string);
  listProjects(projecttype?: number, page?: number, pagesize?: number): Promise<Array<Record<string, unknown>>>;
  fetchCalendar(projectid: string): Promise<Array<Record<string, unknown>>>;
  fetchSlices(projectid: string, slicedate: string, paytype?: string, scene?: string): Promise<Record<string, unknown>>;
  listAdmissionTickets(projectid: string, page?: number, pagesize?: number): Promise<Record<string, unknown>>;
  listSportOrders(page?: number, pagesize?: number): Promise<Record<string, unknown>>;
  listCoupons(statusCode?: number, coupontypes?: string, page?: number, pagesize?: number): Promise<Array<Record<string, unknown>>>;
  listVipMembers(ispay?: number): Promise<Array<Record<string, unknown>>>;
}

export class LibrarySmartWallClient {
  constructor(baseUrl?: string);
  fetchPeopleStats(nonceSeed?: string | null): Promise<Record<string, unknown>>;
  fetchRoomNums(nonceSeed?: string | null): Promise<Record<string, unknown>>;
}

export class PublicCampusClient {
  constructor(wwwBaseUrl?: string, youduBaseUrl?: string);
  fetchAcademicLectures(): Promise<Array<{ path: string; title: string }>>;
  fetchYouduDownloadInfo(): Promise<Record<string, unknown>>;
}
