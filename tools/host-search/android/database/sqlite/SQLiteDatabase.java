package android.database.sqlite;
import android.database.Cursor;
import android.os.CancellationSignal;
import java.io.File;
import java.sql.*;
import java.util.concurrent.atomic.AtomicInteger;
/** Runs unchanged HadithStore SQL on real host SQLite. This is not an Android emulator. */
public final class SQLiteDatabase implements AutoCloseable {
    public static final int OPEN_READWRITE=0, OPEN_READONLY=1, NO_LOCALIZED_COLLATORS=16;
    public static final String JOURNAL_MODE_DELETE="DELETE";
    public static final class OpenParams {
        private final int flags;
        private final String journalMode;
        private OpenParams(int flags,String journalMode){this.flags=flags;this.journalMode=journalMode;}
        public static final class Builder {
            private int flags;
            private String journalMode;
            public Builder setOpenFlags(int flags){this.flags=flags;return this;}
            public Builder setJournalMode(String mode){
                if(!JOURNAL_MODE_DELETE.equals(mode))throw new IllegalArgumentException("Unsupported host journal mode: "+mode);
                journalMode=mode;return this;
            }
            public OpenParams build(){return new OpenParams(flags,journalMode);}
        }
    }
    public static final AtomicInteger fullRecordsRead=new AtomicInteger(),cancellableQueries=new AtomicInteger();
    private final Connection connection;
    private SQLiteDatabase(String path,int flags,String journalMode)throws SQLException{
        String mode=(flags&OPEN_READONLY)!=0?"ro":"rw";
        connection=DriverManager.getConnection("jdbc:sqlite:file:"+path+"?mode="+mode);
        if(journalMode!=null)try(Statement statement=connection.createStatement()){
            statement.execute("PRAGMA journal_mode=DELETE");
        }catch(SQLException e){connection.close();throw e;}
    }
    public static SQLiteDatabase openDatabase(String path,Object factory,int flags){
        return connect(path,flags,null);
    }
    public static SQLiteDatabase openDatabase(File path,OpenParams params){
        return connect(path.getAbsolutePath(),params.flags,params.journalMode);
    }
    private static SQLiteDatabase connect(String path,int flags,String journalMode){
        try{return new SQLiteDatabase(path,flags,journalMode);}catch(SQLException e){throw new IllegalStateException(e);}
    }
    public Cursor rawQuery(String sql,String[] args){return rawQuery(sql,args,null);}
    public Cursor rawQuery(String sql,String[] args,CancellationSignal signal){
        try {
            if(signal!=null){signal.throwIfCanceled();cancellableQueries.incrementAndGet();}
            PreparedStatement statement=connection.prepareStatement(sql);
            if(args!=null)for(int i=0;i<args.length;i++)statement.setString(i+1,args[i]);
            if(signal!=null)signal.setOnCancelListener(()->{try{statement.cancel();}catch(SQLException ignored){}});
            try{
                if(signal!=null)signal.throwIfCanceled();
                return new Cursor(statement,statement.executeQuery(),signal,sql.contains("h.arabic,h.source_ref"));
            }catch(Exception e){statement.close();if(signal!=null)signal.setOnCancelListener(null);throw e;}
        }catch(SQLException e){if(signal!=null)signal.throwIfCanceled();throw new IllegalStateException(e);}
    }
    public void close(){try{connection.close();}catch(SQLException e){throw new IllegalStateException(e);}}
}
