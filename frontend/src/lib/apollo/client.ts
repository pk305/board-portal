import { ApolloClient, ApolloLink, CombinedGraphQLErrors, HttpLink, InMemoryCache } from "@apollo/client";
import { SetContextLink } from "@apollo/client/link/context";
import { ErrorLink } from "@apollo/client/link/error";
import { Observable } from "rxjs";

import { clearSession, getAccessToken, refreshAccessToken } from "@/lib/auth/session";

const authLink = new SetContextLink(async ({ headers }) => {
  const token = getAccessToken() ?? (await refreshAccessToken());
  return { headers: { ...headers, ...(token ? { Authorization: `Bearer ${token}` } : {}) } };
});

/** On an auth error, refresh once and replay the operation; otherwise send to /login. */
const errorLink = new ErrorLink(({ error, operation, forward }) => {
  const authError =
    CombinedGraphQLErrors.is(error) &&
    error.errors.some((e) => /Authentication required|Session expired|Invalid token/i.test(e.message));
  if (!authError || operation.getContext().retried) return;
  return new Observable<ApolloLink.Result>((observer) => {
    refreshAccessToken().then((token) => {
      if (!token) {
        clearSession().finally(() => {
          if (typeof window !== "undefined") window.location.href = "/login";
        });
        observer.complete();
        return;
      }
      operation.setContext(({ headers = {} }) => ({
        retried: true,
        headers: { ...headers, Authorization: `Bearer ${token}` },
      }));
      forward(operation).subscribe(observer);
    });
  });
});

/** `graphqlUrl` comes from the runtime config (PUBLIC_GRAPHQL_URL), never the build. */
export function makeClient(graphqlUrl: string) {
  return new ApolloClient({
    link: ApolloLink.from([errorLink, authLink, new HttpLink({ uri: graphqlUrl, credentials: "omit" })]),
    cache: new InMemoryCache({
      typePolicies: {
        Query: {
          fields: {
            // paginated audit log merges pages
            auditLogs: { keyArgs: ["action", "actorEmail", "objectType", "objectId", "since", "dateFrom", "dateTo"] },
          },
        },
      },
    }),
    defaultOptions: {
      watchQuery: { fetchPolicy: "cache-and-network" },
    },
  });
}
