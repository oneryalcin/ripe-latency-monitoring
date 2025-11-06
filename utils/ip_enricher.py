"""IP enrichment with ASN, organization, country using Team Cymru."""

import socket
import sqlite3
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, List, Optional


class IPEnricher:
    """Enrich IP addresses with ASN, organization, country, prefix, registry."""

    def __init__(self, cache_db_path: str = "data/ip_cache.db"):
        """Initialize IP enricher with SQLite cache.

        Args:
            cache_db_path: Path to SQLite cache database
        """
        self.cache_db_path = Path(cache_db_path)
        self.cache_db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(self.cache_db_path))
        self.conn.row_factory = sqlite3.Row
        self._init_cache()

    def _init_cache(self):
        """Create cache table if not exists."""
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS ip_cache (
                ip TEXT PRIMARY KEY,
                asn INTEGER,
                prefix TEXT,
                country TEXT,
                registry TEXT,
                allocated TEXT,
                as_name TEXT,
                lookup_timestamp INTEGER,
                ttl_expires INTEGER
            )
        """)
        self.conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_ttl_expires
            ON ip_cache(ttl_expires)
        """)
        self.conn.commit()

    def _get_cached(self, ip: str) -> Optional[Dict]:
        """Get cached enrichment data if not expired.

        Args:
            ip: IP address to look up

        Returns:
            Enrichment dict or None if not cached/expired
        """
        now = int(datetime.now(tz=timezone.utc).timestamp())
        row = self.conn.execute(
            "SELECT * FROM ip_cache WHERE ip = ? AND ttl_expires > ?",
            (ip, now)
        ).fetchone()

        if row:
            return {
                'ip': row['ip'],
                'asn': row['asn'],
                'prefix': row['prefix'],
                'country': row['country'],
                'registry': row['registry'],
                'allocated': row['allocated'],
                'as_name': row['as_name'],
            }
        return None

    def _cache_result(self, ip: str, data: Dict, ttl_days: int = 30):
        """Cache enrichment result.

        Args:
            ip: IP address
            data: Enrichment data dict
            ttl_days: Cache TTL in days (default 30)
        """
        now = int(datetime.now(tz=timezone.utc).timestamp())
        ttl_expires = now + (ttl_days * 86400)

        self.conn.execute("""
            INSERT OR REPLACE INTO ip_cache
            (ip, asn, prefix, country, registry, allocated, as_name,
             lookup_timestamp, ttl_expires)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            ip,
            data.get('asn'),
            data.get('prefix'),
            data.get('country'),
            data.get('registry'),
            data.get('allocated'),
            data.get('as_name'),
            now,
            ttl_expires
        ))
        self.conn.commit()

    def _query_team_cymru(self, ips: List[str]) -> Dict[str, Dict]:
        """Query Team Cymru whois service for multiple IPs.

        Args:
            ips: List of IP addresses to query

        Returns:
            Dict mapping IP to enrichment data
        """
        if not ips:
            return {}

        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(30)
            sock.connect(('whois.cymru.com', 43))

            # Bulk query format
            query = 'begin\nverbose\n' + '\n'.join(ips) + '\nend\n'
            sock.sendall(query.encode())

            response = b''
            while True:
                data = sock.recv(4096)
                if not data:
                    break
                response += data

            sock.close()

            # Parse response
            return self._parse_cymru_response(response.decode())

        except Exception as e:
            print(f"Team Cymru query failed: {e}")
            return {}

    def _parse_cymru_response(self, response: str) -> Dict[str, Dict]:
        """Parse Team Cymru bulk response.

        Format:
        AS      | IP               | BGP Prefix          | CC | Registry | Allocated  | AS Name
        16509   | 52.95.16.123     | 52.95.16.0/21       | US | arin     | 1991-12-19 | AMAZON-02, US

        Args:
            response: Raw response from Team Cymru

        Returns:
            Dict mapping IP to enrichment data
        """
        results = {}

        for line in response.split('\n'):
            # Skip header and empty lines
            if not line or line.startswith('AS') or line.startswith('Bulk'):
                continue

            # Parse fields (pipe-separated)
            parts = [p.strip() for p in line.split('|')]
            if len(parts) < 7:
                continue

            try:
                asn_str, ip, prefix, country, registry, allocated, as_name = parts

                # Parse ASN (may be "NA" or empty)
                asn = None
                if asn_str and asn_str != 'NA':
                    asn = int(asn_str)

                results[ip] = {
                    'asn': asn,
                    'prefix': prefix if prefix and prefix != 'NA' else None,
                    'country': country if country and country != 'NA' else None,
                    'registry': registry if registry and registry != 'NA' else None,
                    'allocated': allocated if allocated and allocated != 'NA' else None,
                    'as_name': as_name if as_name and as_name != 'NA' else None,
                }
            except (ValueError, IndexError) as e:
                print(f"Failed to parse line: {line} - {e}")
                continue

        return results

    def enrich_ips(self, ips: List[str]) -> Dict[str, Dict]:
        """Enrich multiple IPs with ASN, org, country (batch operation).

        Args:
            ips: List of unique IP addresses

        Returns:
            Dict mapping IP to enrichment data
        """
        results = {}
        uncached_ips = []

        # Check cache first
        for ip in ips:
            cached = self._get_cached(ip)
            if cached:
                results[ip] = cached
            else:
                uncached_ips.append(ip)

        # Bulk query Team Cymru for uncached IPs
        if uncached_ips:
            cymru_results = self._query_team_cymru(uncached_ips)

            for ip, data in cymru_results.items():
                # Cache the result
                self._cache_result(ip, data)
                results[ip] = data

        return results

    def enrich_ip(self, ip: str) -> Dict:
        """Enrich single IP address.

        Args:
            ip: IP address

        Returns:
            Enrichment data dict
        """
        results = self.enrich_ips([ip])
        return results.get(ip, {
            'asn': None,
            'prefix': None,
            'country': None,
            'registry': None,
            'allocated': None,
            'as_name': None,
        })

    def get_cache_stats(self) -> Dict:
        """Get cache statistics.

        Returns:
            Dict with cache stats
        """
        total = self.conn.execute("SELECT COUNT(*) FROM ip_cache").fetchone()[0]
        now = int(datetime.now(tz=timezone.utc).timestamp())
        expired = self.conn.execute(
            "SELECT COUNT(*) FROM ip_cache WHERE ttl_expires <= ?", (now,)
        ).fetchone()[0]

        return {
            'total_entries': total,
            'expired_entries': expired,
            'valid_entries': total - expired,
        }

    def cleanup_expired(self):
        """Remove expired entries from cache."""
        now = int(datetime.now(tz=timezone.utc).timestamp())
        self.conn.execute("DELETE FROM ip_cache WHERE ttl_expires <= ?", (now,))
        self.conn.commit()

    def close(self):
        """Close database connection."""
        if self.conn:
            self.conn.close()

    def __enter__(self):
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()
